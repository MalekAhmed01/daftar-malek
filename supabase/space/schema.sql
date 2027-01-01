-- Shared projects (issue #115): projects, their people, agreements and work that several accounts see and change together.
-- Run in Supabase > SQL Editor, AFTER supabase/beta/schema.sql, in the same project. Safe to run again. Then run rls_test.sql.
--
-- Two levels and no more: a project may sit under one parent. A member of the parent sees the parent and everything under it,
-- also what is added later; a member of a project under it sees that one only. The owner of a parent owns everything under it.
--
-- How it is kept safe:
--   * Reading: Row Level Security. A signed-in person sees rows of the projects they can reach now, and nothing else.
--   * Writing: nobody can write to a table. Every change goes through a function below, which checks who is asking, so nobody can
--     write in someone else's name. The personal table (docs) is not touched and stays closed to its owner.
--   * The log is written by triggers, and no function or grant can change it.
--   * Account ids never reach the page: a person is known by their id in «people».
--   * An invite by email is for the account with that address, so «Confirm email» must be ON in Supabase > Authentication.
-- Errors the page understands: the HTTP status is in the code (PT403 = 403, PostgREST), the reason is one word in the message.

create schema if not exists share_private;   -- not one of the schemas the API exposes
revoke all on schema share_private from public, anon, authenticated;
grant usage on schema share_private to authenticated;

-- ---------- tables ----------
create table if not exists public.people (
  id      uuid primary key default gen_random_uuid(),
  user_id uuid unique references auth.users(id) on delete set null    -- empty after the account is deleted
);

create table if not exists public.projects (
  id          uuid primary key,
  parent_id   uuid references public.projects(id),
  name        text not null check (length(name) between 1 and 120),
  version     int not null default 0,             -- of the name: two people renaming do not overwrite each other
  rev         bigint not null default 0,          -- moves with every change in the project: the page asks «anything after rev?»
  created_by  uuid not null references public.people(id),
  created_at  timestamptz not null default now(),
  archived_at timestamptz
);
create index if not exists projects_parent on public.projects (parent_id);

-- A member keeps their row after leaving, so old work keeps its name.
create table if not exists public.project_members (
  project_id uuid not null references public.projects(id),
  person_id  uuid not null references public.people(id),
  user_id    uuid references auth.users(id) on delete set null,
  role       text not null default 'member' check (role in ('owner','member')),
  name       text not null check (length(name) between 1 and 40),
  joined_at  timestamptz not null default now(),
  removed_at timestamptz,
  primary key (project_id, person_id),
  unique (project_id, user_id)
);
alter table public.project_members add column if not exists named_at timestamptz;   -- they changed their own name themself (project_member_name)
create unique index if not exists project_members_owner on public.project_members (project_id) where role = 'owner';
create index if not exists project_members_user on public.project_members (user_id) where removed_at is null;

create table if not exists public.project_invites (
  id         uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id),
  token_hash text unique,                         -- a link: it is shown once and never stored
  email      text,                                -- or an address: only the account that has it can answer. Emptied when the invite is closed
  created_by uuid not null references public.people(id),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '7 days',
  used_at    timestamptz,
  used_by    uuid references public.people(id),
  revoked_at timestamptz,
  check (used_at is not null or revoked_at is not null or (token_hash is null) <> (email is null))
);
create index if not exists project_invites_project on public.project_invites (project_id);
create index if not exists project_invites_email on public.project_invites (email) where email is not null;

-- What was agreed for a project. One is current; a new one archives the one before it.
create table if not exists public.project_deals (
  id          uuid primary key,
  project_id  uuid not null references public.projects(id),
  count       int  not null check (count between 1 and 999),
  starts_on   date not null check (starts_on between '2000-01-01' and '2100-01-01'),
  ends_on     date not null check (ends_on between '2000-01-01' and '2100-01-01'),
  terms       text not null default '' check (length(terms) <= 2000),
  link        text not null default '' check (link = '' or (length(link) <= 500 and link ~* '^https?://[^[:space:]]+$')),
  version     int  not null default 1,            -- an approval belongs to one version, so an edit needs approval again
  created_by  uuid not null references public.people(id),
  created_at  timestamptz not null default now(),
  archived_at timestamptz,
  check (ends_on >= starts_on),
  unique (id, project_id)
);
create unique index if not exists project_deals_current on public.project_deals (project_id) where archived_at is null;

-- The price is apart from the agreement: a member of one project under a parent reads the agreement, not the price.
create table if not exists public.project_prices (
  deal_id    uuid primary key,
  project_id uuid not null,
  price      numeric(12,2) check (price >= 0 and price <> 'NaN'),   -- NaN is above every number here
  currency   text check (currency in ('EGP','USD','SAR','AED','KWD','QAR','EUR')),
  check ((price is null) = (currency is null)),
  foreign key (deal_id, project_id) references public.project_deals (id, project_id)
);

create table if not exists public.project_approvals (
  deal_id     uuid not null,
  project_id  uuid not null,
  person_id   uuid not null references public.people(id),
  version     int  not null,
  approved_at timestamptz not null default now(),
  primary key (deal_id, person_id, version),
  foreign key (deal_id, project_id) references public.project_deals (id, project_id)
);

-- Videos and simple tasks. Only a video that reached «delivered» counts in the agreement.
create table if not exists public.project_items (
  id          uuid primary key,
  project_id  uuid not null references public.projects(id),
  kind        text not null check (kind in ('video','task')),
  title       text not null check (length(title) between 1 and 200),
  assignees   uuid[] not null check (cardinality(assignees) <= 10),   -- people ids; more than one = any of them can finish it; none = anyone
  due_on      date check (due_on between '2000-01-01' and '2100-01-01'),
  stage       text not null default 'todo',
  done_on     date,                               -- the day in Cairo, so everybody counts the same
  done_at     timestamptz,
  done_by     uuid references public.people(id),
  deal_id     uuid,                               -- set when an agreement is closed: this video was counted there
  rev         int not null default 0,
  created_by  uuid not null references public.people(id),
  created_at  timestamptz not null default now(),
  archived_at timestamptz,
  constraint project_items_stage check ((kind = 'video' and stage in ('todo','doing','draft','changes','delivered')) or (kind = 'task' and stage in ('todo','done'))),
  constraint project_items_done check ((stage in ('delivered','done')) = (done_at is not null) and (done_at is null) = (done_on is null) and (done_at is null) = (done_by is null)),
  foreign key (deal_id, project_id) references public.project_deals (id, project_id)
);
create index if not exists project_items_project on public.project_items (project_id) where archived_at is null;

create table if not exists public.project_log (
  id         bigint generated always as identity primary key,
  project_id uuid not null references public.projects(id),
  at         timestamptz not null default now(),
  member_id  uuid references public.people(id),
  entity     text not null,
  entity_id  uuid not null,
  action     text not null check (action in ('insert','update')),
  changes    jsonb not null                       -- {"field": [from, to]}
);
create index if not exists project_log_project on public.project_log (project_id, id);

-- ---------- one level only ----------
create or replace function share_private.one_level() returns trigger
language plpgsql security definer set search_path = '' as $$
declare above uuid;
begin
  if new.parent_id = new.id then raise exception using errcode = 'PT422', message = 'one_level'; end if;
  -- the lock makes two moves at the same moment wait for each other, so they cannot build a third level between them
  select p.parent_id into above from public.projects p where p.id = new.parent_id for update;
  if above is not null or exists (select 1 from public.projects c where c.parent_id = new.id) then raise exception using errcode = 'PT422', message = 'one_level'; end if;
  return new;
end $$;
drop trigger if exists projects_one_level on public.projects;
create trigger projects_one_level before insert or update of parent_id on public.projects for each row when (new.parent_id is not null) execute function share_private.one_level();

-- ---------- who is asking ----------
-- security definer: these read the tables for the row rules without going through the rules again
create or replace function share_private.me() returns uuid
language sql stable security definer set search_path = '' as $$
  select id from public.people where user_id = (select auth.uid())
$$;
-- what I can reach: what I am on, and what is under it; nothing archived or under something archived.
-- It starts from my own rows, so its cost does not grow with other people's projects.
create or replace function share_private.visible() returns setof uuid
language sql stable security definer set search_path = '' as $$
  with mine as (select project_id from public.project_members where user_id = (select auth.uid()) and removed_at is null)
  select p.id from public.projects p left join public.projects up on up.id = p.parent_id
  where p.archived_at is null and up.archived_at is null
    and p.id in (select project_id from mine union all select c.id from public.projects c join mine on c.parent_id = mine.project_id)
$$;
-- where I am one of the people of the top level: the parent, or a project that has none. Money and agreements are theirs.
-- A top level without an owner (its owner's account was deleted) may have been under a parent, so nobody there counts.
create or replace function share_private.rooted() returns setof uuid
language sql stable security definer set search_path = '' as $$
  select p.id from public.projects p join public.project_members m on m.project_id = coalesce(p.parent_id, p.id)
  where m.user_id = (select auth.uid()) and m.removed_at is null and p.id in (select share_private.visible())
    and exists (select 1 from public.project_members o where o.project_id = m.project_id and o.role = 'owner' and o.removed_at is null)
$$;
create or replace function share_private.owned() returns setof uuid
language sql stable security definer set search_path = '' as $$
  select p.id from public.projects p
  where p.id in (select share_private.visible())
    and exists (select 1 from public.project_members m where m.project_id in (p.id, p.parent_id) and m.user_id = (select auth.uid()) and m.removed_at is null and m.role = 'owner')
$$;
-- the parent's id, only for someone who can reach the parent: everybody else learns nothing about it
create or replace function share_private.parent_of(p_project uuid) returns uuid
language sql stable security definer set search_path = '' as $$
  select p.parent_id from public.projects p join public.projects up on up.id = p.parent_id
  where p.id = p_project and up.archived_at is null
    and exists (select 1 from public.project_members m where m.project_id = up.id and m.user_id = (select auth.uid()) and m.removed_at is null)
$$;
-- who is on a project now: its own members and its parent's
create or replace function share_private.people_on(p_project uuid) returns setof uuid
language sql stable security definer set search_path = '' as $$
  select distinct m.person_id from public.projects p join public.project_members m on m.project_id in (p.id, p.parent_id)
  where p.id = p_project and m.removed_at is null
$$;
-- the names the page shows for one project: who is on it now, and who was, so old work keeps its name
create or replace function share_private.roster(p_project uuid) returns jsonb
language sql stable security definer set search_path = '' as $$
  with p as (select id, parent_id from public.projects where id = p_project and id in (select share_private.visible())),
  r as (
    select distinct on (m.person_id) m.person_id, m.name, m.role, m.joined_at, m.removed_at is not null as removed,
      m.project_id <> p.id and p.id in (select share_private.rooted()) as inherited   -- only the parent's people hear of a parent
    from p join public.project_members m on m.project_id = p.id or (m.project_id = p.parent_id and m.removed_at is null)
    order by m.person_id, m.removed_at is not null, m.project_id <> p.id)
  select coalesce(jsonb_agg(jsonb_build_object('id', person_id, 'name', name, 'role', role, 'joined_at', joined_at, 'removed', removed, 'inherited', inherited) order by joined_at, person_id), '[]') from r
$$;
-- The address of whoever is signed in, once Supabase has confirmed it: an account that only typed an address must not find its invites.
create or replace function share_private.my_email() returns text
language sql stable security definer set search_path = '' as $$
  select lower(email) from auth.users where id = (select auth.uid()) and email_confirmed_at is not null
$$;

-- ---------- reading ----------
do $$
declare t text;
begin
  foreach t in array array['people','projects','project_members','project_invites','project_deals','project_prices','project_approvals','project_items','project_log'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on public.%I from public, anon, authenticated', t);
    execute format('drop policy if exists %I on public.%I', t || '_select', t);
  end loop;
end $$;
-- column by column: a grant on the whole table also shows its hidden columns, and xmin is one counter for everybody in the database
do $$
declare t text;
begin
  foreach t in array array['project_deals','project_prices','project_approvals','project_items'] loop
    execute format('grant select (%s) on public.%I to authenticated', (select string_agg(quote_ident(attname), ', ' order by attnum) from pg_catalog.pg_attribute
      where attrelid = format('public.%I', t)::regclass and attnum > 0 and not attisdropped), t);
  end loop;
end $$;
grant select (project_id, at, member_id, entity, entity_id, action, changes) on public.project_log to authenticated;     -- not id: one counter for everybody, its gaps tell how much others write
revoke all on sequence public.project_log_id_seq from public, anon, authenticated;     -- and the counter itself
grant select (id, name, version, rev, created_by, created_at, archived_at) on public.projects to authenticated;           -- not parent_id
grant select (project_id, person_id, role, name, joined_at, removed_at) on public.project_members to authenticated;       -- not the account id
grant select (id, project_id, email, created_by, created_at, expires_at, used_at, used_by, revoked_at) on public.project_invites to authenticated;   -- not the hash
-- «people» has no grant and no rule: it is closed

create policy projects_select          on public.projects          for select to authenticated using (id         in (select share_private.visible()));
create policy project_members_select   on public.project_members   for select to authenticated using (project_id in (select share_private.visible()));
create policy project_invites_select   on public.project_invites   for select to authenticated using (project_id in (select share_private.owned()));
create policy project_deals_select     on public.project_deals     for select to authenticated using (project_id in (select share_private.visible()));
create policy project_prices_select    on public.project_prices    for select to authenticated using (project_id in (select share_private.rooted()));
create policy project_approvals_select on public.project_approvals for select to authenticated using (project_id in (select share_private.visible()));
create policy project_items_select     on public.project_items     for select to authenticated using (project_id in (select share_private.visible()));
create policy project_log_select       on public.project_log       for select to authenticated using (project_id in (select share_private.visible())
                                                                   and (entity <> 'price' or project_id in (select share_private.rooted()))
                                                                   and (entity <> 'invite' or project_id in (select share_private.owned())));

-- These two run as the person asking (security invoker), so the rules above decide what is in the answer.
create or replace function public.project_list() returns jsonb
language sql stable security invoker set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', p.id, 'name', p.name, 'parent_id', share_private.parent_of(p.id), 'rev', p.rev,
           'role', case when p.id in (select share_private.owned()) then 'owner' else 'member' end) order by p.created_at, p.id), '[]')
  from public.projects p
$$;

-- Everything the page shows of one project, in one answer; null when nothing changed since p_rev.
create or replace function public.project_state(p_project uuid, p_rev bigint default null) returns jsonb
language plpgsql stable security invoker set search_path = '' as $$
declare v_id uuid; v_name text; v_version int; v_rev bigint;
begin
  select id, name, version, rev into v_id, v_name, v_version, v_rev from public.projects where id = p_project;
  if v_id is null then raise exception using errcode = 'PT403', message = 'not_member'; end if;
  if v_rev = p_rev then return null; end if;
  return jsonb_build_object(
    'id', v_id, 'name', v_name, 'version', v_version, 'rev', v_rev, 'parent_id', share_private.parent_of(v_id), 'me', share_private.me(),
    'money', v_id in (select share_private.rooted()),   -- false: the price is not mine to see, which is not «no price»
    'members', share_private.roster(v_id),
    'invite',  (select jsonb_build_object('expires_at', expires_at) from public.project_invites
                where project_id = v_id and used_at is null and revoked_at is null and expires_at > now() and email is null order by created_at desc limit 1),
    'invites', (select coalesce(jsonb_agg(jsonb_build_object('id', id, 'email', email, 'expires_at', expires_at) order by created_at, id), '[]') from public.project_invites
                where project_id = v_id and used_at is null and revoked_at is null and expires_at > now() and email is not null),   -- the row rules leave this empty for all but the owner
    'deals',   (select coalesce(jsonb_agg(jsonb_build_object('id', d.id, 'count', d.count, 'starts_on', d.starts_on, 'ends_on', d.ends_on,
                    'terms', d.terms, 'link', d.link, 'version', d.version, 'price', p.price, 'currency', p.currency,
                    'approvals', (select coalesce(jsonb_agg(jsonb_build_object('member_id', a.person_id, 'at', a.approved_at) order by a.approved_at), '[]')
                                  from public.project_approvals a where a.deal_id = d.id and a.version = d.version))), '[]')
                from public.project_deals d left join public.project_prices p on p.deal_id = d.id where d.project_id = v_id and d.archived_at is null),
    'items',   (select coalesce(jsonb_agg(jsonb_build_object('id', i.id, 'kind', i.kind, 'title', i.title, 'assignees', i.assignees, 'due_on', i.due_on,
                    'stage', i.stage, 'done_on', i.done_on, 'done_at', i.done_at, 'done_by', i.done_by, 'deal_id', i.deal_id, 'rev', i.rev) order by i.created_at, i.id), '[]')
                from public.project_items i where i.project_id = v_id and i.archived_at is null));
end $$;

-- ---------- helpers for the write functions (closed to everybody) ----------
-- One family (a parent and what is under it) changes one thing at a time: every write locks the top of the family first.
create or replace function share_private.lock(p_project uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare top uuid;
begin
  select coalesce(parent_id, id) into top from public.projects where id = p_project;
  perform 1 from public.projects where id = top for update;
  -- it was moved while this waited
  if top is distinct from (select coalesce(parent_id, id) from public.projects where id = p_project) then raise exception using errcode = 'PT409', message = 'changed'; end if;
end $$;

-- Every write starts here: the person can reach the project (and owns it when p_owner), checked again after the lock.
create or replace function share_private.enter(p_project uuid, p_owner boolean default false) returns uuid
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  if not exists (select 1 from share_private.visible() x where x = p_project) then raise exception using errcode = 'PT403', message = 'not_member'; end if;
  perform share_private.lock(p_project);
  -- read again: they may have been removed, or the project closed, while this waited for the lock
  if not exists (select 1 from share_private.visible() x where x = p_project) then raise exception using errcode = 'PT403', message = 'not_member'; end if;
  if p_owner and not exists (select 1 from share_private.owned() x where x = p_project) then raise exception using errcode = 'PT403', message = 'not_owner'; end if;
  return share_private.me();
end $$;

-- the person for whoever is signed in
create or replace function share_private.person() returns uuid
language sql security definer set search_path = '' as $$
  insert into public.people (user_id) values (auth.uid()) on conflict (user_id) do update set user_id = excluded.user_id returning id
$$;

-- What a name looks like, to compare two of them: no letter case, no invisible characters, and one form of each letter.
create or replace function share_private.name_key(p_text text) returns text
language sql immutable set search_path = '' as $$
  select btrim(regexp_replace(lower(normalize(regexp_replace(p_text, '[\u00AD\u034F\u061C\u115F\u1160\u17B4\u17B5\u180B-\u180E\u200B-\u200F\u202A-\u202E\u2060-\u206F\u2800\u3164\uFE00-\uFE0F\uFEFF\uFFA0\U000E0000-\U000E007F\U000E0100-\U000E01EF]', '', 'g'), NFKC)), '[[:space:]]+', ' ', 'g'))
$$;
-- one clean line of text: no line breaks, control characters or characters that turn the direction of what follows, single spaces, not
-- empty to the eye, not longer than p_max. The joiners stay: some emoji and some languages are written with them
create or replace function share_private.txt(p_text text, p_max int) returns text
language plpgsql immutable set search_path = '' as $$
declare t text := btrim(regexp_replace(regexp_replace(coalesce(p_text, ''), '[\u061C\u200B\u200E\u200F\u202A-\u202E\u2060-\u2069\uFEFF]', '', 'g'), '[[:space:][:cntrl:]]+', ' ', 'g'));
begin
  if share_private.name_key(t) = '' or length(t) > p_max then raise exception using errcode = 'PT422', message = 'bad_text'; end if;
  return t;
end $$;

-- Ten people at most on any project, the inherited ones counted. Would one more (p_person) on p_project still fit, there and
-- in everything under it (not what is archived: project_archive asks again when it comes back)? With p_pending, open invites by email count as people too.
create or replace function share_private.fits(p_project uuid, p_person uuid, p_pending boolean default false) returns boolean
language sql stable security definer set search_path = '' as $$
  select not exists (
    select 1 from public.projects q where (q.id = p_project or q.parent_id = p_project and q.archived_at is null) and
      (select count(*) from (select share_private.people_on(q.id) union select p_person) x)
      + case when p_pending then (select count(*) from public.project_invites i where i.project_id in (q.id, q.parent_id) and i.used_at is null
          and i.revoked_at is null and i.expires_at > now() and i.email is not null) else 0 end > 10)
$$;

-- two people who see each other cannot carry one name: here, above and below
create or replace function share_private.name_taken(p_project uuid, p_person uuid, p_name text) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.projects p join public.projects q on q.id in (p.id, p.parent_id) or q.parent_id = p.id
    join public.project_members m on m.project_id = q.id
    where p.id = p_project and m.removed_at is null and m.person_id <> p_person and share_private.name_key(m.name) = share_private.name_key(p_name))
$$;

-- the invites by email waiting for this person on these projects
create or replace function share_private.uninvite(p_person uuid, p_projects uuid[]) returns void
language sql security definer set search_path = '' as $$
  update public.project_invites set revoked_at = now(), email = null
  where project_id = any(p_projects) and used_at is null and revoked_at is null
    and email = (select lower(u.email) from public.people w join auth.users u on u.id = w.user_id where w.id = p_person)
$$;

-- Someone can no longer reach these projects: what was on them is on nobody, and where their name is on old work it stays.
create or replace function share_private.lose(p_person uuid, p_projects uuid[], p_name text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.project_members as x (project_id, person_id, user_id, name, removed_at)
  select q, p_person, (select user_id from public.people where id = p_person), p_name, now() from unnest(p_projects) q
  where exists (select 1 from public.project_items i where i.project_id = q and (p_person = any(i.assignees) or p_person in (i.created_by, i.done_by)))
     or exists (select 1 from public.project_approvals a where a.project_id = q and a.person_id = p_person)
     or exists (select 1 from public.project_log l where l.project_id = q and l.member_id = p_person)
  -- they left before, under another name: the last one counts, the old one may be somebody else's by now
  on conflict (project_id, person_id) do update set name = excluded.name where x.removed_at is not null and x.name <> excluded.name;
  update public.project_items set assignees = array_remove(assignees, p_person), rev = rev + 1
  where project_id = any(p_projects) and p_person = any(assignees);
end $$;

-- What someone who was taken off a project can still reach: the project itself through its parent, and the projects under it they were
-- added to by themselves, the archived ones too (they would see them again when they come back).
create or replace function share_private.still_on(p_project uuid, p_person uuid) returns jsonb
language sql stable security definer set search_path = '' as $$
  select jsonb_build_object(
    'still_sees', p_person in (select share_private.people_on(p_project)),
    'also_on', (select coalesce(jsonb_agg(q.id order by q.created_at, q.id), '[]') from public.projects q join public.project_members m on m.project_id = q.id
                where q.parent_id = p_project and m.person_id = p_person and m.removed_at is null))
$$;

-- Takes a person's own row off a project (removed by the owner, or leaving), and says what they can still reach.
create or replace function share_private.take_off(p_project uuid, p_person uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare nm text; gone uuid[];
begin
  update public.project_members set removed_at = now() where project_id = p_project and person_id = p_person and removed_at is null returning name into nm;
  -- they may hold an open link, to the parent too
  update public.project_invites set revoked_at = now() where project_id in (select q.id from public.projects q, public.projects p
    where p.id = p_project and (q.id = p.id or q.parent_id = p.id or q.id = p.parent_id)) and used_at is null and revoked_at is null and email is null;
  -- nor may an invite waiting for them bring them back
  perform share_private.uninvite(p_person, array(select q.id from public.projects q, public.projects p
    where p.id = p_project and (q.id = p.id or q.parent_id = p.id or q.id = p.parent_id)));
  select coalesce(array_agg(q.id), '{}') into gone from public.projects q
    where (q.id = p_project or q.parent_id = p_project) and p_person not in (select share_private.people_on(q.id));
  perform share_private.lose(p_person, gone, nm);
  return share_private.still_on(p_project, p_person);
end $$;

-- may this person change this item? it is on them, or on nobody who is still here
create or replace function share_private.item(p_project uuid, p_id uuid, p_me uuid) returns public.project_items
language plpgsql security definer set search_path = '' as $$
declare i public.project_items;
begin
  select * into i from public.project_items where id = p_id and project_id = p_project;
  if not found then raise exception using errcode = 'PT409', message = 'gone'; end if;
  if not (p_me = any(i.assignees) or not exists (select 1 from share_private.people_on(p_project) x where x = any(i.assignees))) then
    raise exception using errcode = 'PT403', message = 'not_yours'; end if;
  return i;
end $$;

-- ---------- the log ----------
-- parent_id is never written: a member of one project must not learn what is above it. A move is logged in the parent's log instead.
create or replace function share_private.log() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
  o jsonb := case when tg_op = 'UPDATE' then to_jsonb(old) else '{}' end;
  n jsonb := to_jsonb(new);
  pid uuid := coalesce(n ->> 'project_id', n ->> 'id')::uuid;
  ch jsonb;
begin
  select jsonb_object_agg(k, jsonb_build_array(o -> k, n -> k)) into ch from jsonb_object_keys(n) k
  where k <> all (array['id','project_id','parent_id','user_id','person_id','token_hash','email','rev','created_by','created_at','joined_at','named_at'])
    and coalesce(o -> k, 'null') <> coalesce(n -> k, 'null');
  if ch is null then return null; end if;
  insert into public.project_log (project_id, member_id, entity, entity_id, action, changes)
  values (pid, share_private.me(), tg_argv[0], coalesce(n ->> 'id', n ->> 'deal_id', n ->> 'person_id')::uuid, lower(tg_op), ch);
  -- the people of a parent are on everything under it, so a change in them is news there too
  update public.projects set rev = rev + 1 where id = pid or (tg_table_name = 'project_members' and parent_id = pid);
  return null;
end $$;
do $$
declare t text[];
begin
  foreach t slice 1 in array array[['project_members','member'],['project_invites','invite'],['project_deals','deal'],
                                   ['project_prices','price'],['project_approvals','approval'],['project_items','item']] loop
    execute format('drop trigger if exists project_log on public.%I', t[1]);
    execute format('create trigger project_log after insert or update on public.%I for each row execute function share_private.log(%L)', t[1], t[2]);
  end loop;
end $$;
drop trigger if exists project_log on public.projects;
create trigger project_log after insert or update of name, archived_at on public.projects for each row execute function share_private.log('project');

-- ---------- an account is deleted ----------
-- The projects the account is on are locked first, as every other write does. Also called by delete_my_account() (supabase/beta/schema.sql) before the
-- account's row is touched: a deletion that held that row and then waited here, while a write under the parent needed the row, waited in a circle.
create or replace function share_private.leaving(p_user uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare held uuid[]; tops uuid[];
begin
  loop
    begin
      select coalesce(array_agg(distinct coalesce(p.parent_id, p.id)), '{}') into held
        from public.project_members m join public.projects p on p.id = m.project_id where m.user_id = p_user and m.removed_at is null;
      perform 1 from public.projects where id = any(held) order by id for update;
      select coalesce(array_agg(distinct coalesce(p.parent_id, p.id)), '{}') into tops
        from public.project_members m join public.projects p on p.id = m.project_id where m.user_id = p_user and m.removed_at is null;
      if tops <@ held then return; end if;
      -- one moved while this waited. The error undoes this block, which lets go of what it holds: asking for one more while holding the others could be a circle
      raise exception using errcode = 'PT409', message = 'changed';
    exception when sqlstate 'PT409' then null;
    end;
  end loop;
end $$;
-- It leaves every project. Where it owned a parent (or a project without one), the member of that project who has been on it
-- the longest takes over, with everything under it. Someone who is on one project under it only never becomes an owner: with
-- nobody else on the parent, such a project goes on by itself, without an owner, and the parent is closed.
create or replace function share_private.account_gone() returns trigger
language plpgsql security definer set search_path = '' as $$
declare me uuid; top uuid; heir uuid; family uuid[]; r record;
begin
  select id into me from public.people where user_id = old.id;
  if me is null then return old; end if;
  perform share_private.leaving(old.id);
  -- on a parent: their name stays on the old work under it
  for r in select project_id, name from public.project_members where person_id = me and removed_at is null loop
    perform share_private.lose(me, array(select id from public.projects where parent_id = r.project_id), r.name);
  end loop;
  for top in select p.id from public.projects p join public.project_members m on m.project_id = p.id
             where p.parent_id is null and m.person_id = me and m.role = 'owner' and m.removed_at is null order by p.id loop
    select array_agg(id) into family from public.projects where id = top or parent_id = top;
    -- the invites were this owner's to give, not the next one's
    update public.project_invites set revoked_at = now(), email = null where project_id = any(family) and used_at is null and revoked_at is null;
    select person_id into heir from public.project_members
      where project_id = top and removed_at is null and person_id <> me and user_id is not null order by joined_at, person_id limit 1;
    if heir is not null then
      update public.project_members set role = 'member' where person_id = me and project_id = any(family);
      insert into public.project_members as x (project_id, person_id, user_id, name, role)
        select f, m.person_id, m.user_id, m.name, 'owner' from unnest(family) f, public.project_members m where m.project_id = top and m.person_id = heir
        on conflict (project_id, person_id) do update set role = 'owner', removed_at = null, name = case when x.removed_at is null then x.name else excluded.name end;
    else
      insert into public.project_log (project_id, member_id, entity, entity_id, action, changes)
        select c.id, me, 'project', c.id, 'update', '{"owner": [true, false]}' from public.projects c where c.parent_id = top
          and exists (select 1 from public.project_members m where m.project_id = c.id and m.removed_at is null and m.person_id <> me);
      -- one that was hidden by an archived parent stays archived
      update public.projects c set parent_id = null, archived_at = coalesce(c.archived_at, (select u.archived_at from public.projects u where u.id = top)), rev = c.rev + 1
        where c.parent_id = top and exists (select 1 from public.project_members m where m.project_id = c.id and m.removed_at is null and m.person_id <> me);
      update public.projects set archived_at = coalesce(archived_at, now()) where id = top;
    end if;
  end loop;
  update public.project_members set removed_at = now(), role = 'member' where person_id = me and removed_at is null;
  update public.project_items set assignees = array_remove(assignees, me), rev = rev + 1 where me = any(assignees);
  return old;
end $$;
create or replace trigger share_account_gone before delete on auth.users for each row execute function share_private.account_gone();

-- ---------- writing: projects ----------
-- The page makes the ids, so a request that is sent twice (the answer got lost) makes one row. The same id with other content is not a
-- repeat: it is refused as «changed», never answered as if it were saved.
-- p_version empty = a new project, under p_parent or by itself. p_my_name is needed by itself only: under a parent its owner is the owner.
create or replace function public.project_save(p_id uuid, p_name text, p_parent uuid default null, p_my_name text default null, p_version int default null) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid; nm text := share_private.txt(p_name, 120); mine text; p public.projects;
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  if p_id is null then raise exception using errcode = 'PT422', message = 'bad_project'; end if;
  if p_version is not null then
    perform share_private.enter(p_id);
    if p_id not in (select share_private.rooted()) then raise exception using errcode = 'PT403', message = 'not_yours'; end if;
    update public.projects set name = nm, version = version + 1 where id = p_id and version = p_version;
    if not found then raise exception using errcode = 'PT409', message = 'changed'; end if;
    return;
  end if;
  if p_parent is not null then
    me := share_private.enter(p_parent);
    -- only the owner makes a project a parent. The answer is the same for a project under a parent, which never has any under it,
    -- so it tells its members nothing
    if p_parent not in (select share_private.owned()) and not exists (select 1 from public.projects where parent_id = p_parent) then
      raise exception using errcode = 'PT403', message = 'not_owner'; end if;
    if (select parent_id from public.projects where id = p_parent) is not null then raise exception using errcode = 'PT422', message = 'one_level'; end if;
  end if;
  select * into p from public.projects where id = p_id;
  if found then
    if p.parent_id is null and p_parent is null and p_id in (select share_private.owned()) then
      me := share_private.enter(p_id);
      select * into p from public.projects where id = p_id;   -- as it is after the lock
    end if;
    -- sent again with no rename since: the names may have been corrected meanwhile
    if p.parent_id is null and p_parent is null and p.version = 0 and p_id in (select share_private.owned()) then
      update public.projects set name = nm where id = p_id;
      -- not a name they changed since then
      if not exists (select 1 from public.project_members where project_id = p_id and person_id = me and named_at is not null) then
        mine := share_private.txt(p_my_name, 40);
        if share_private.name_taken(p_id, me, mine) then raise exception using errcode = 'PT409', message = 'name_taken'; end if;
        update public.project_members set name = mine where person_id = me and project_id in (select id from public.projects where id = p_id or parent_id = p_id);
      end if;
      return;
    end if;
    if share_private.parent_of(p_id) is not distinct from p_parent and p.name = nm and p_id in (select share_private.visible()) then return; end if;
    raise exception using errcode = 'PT409', message = 'changed';
  end if;
  me := share_private.person();
  if p_parent is null then
    if (select count(*) from public.projects x where x.parent_id is null and x.id in (select share_private.owned())) >= 100 then
      raise exception using errcode = 'PT409', message = 'too_many'; end if;
    insert into public.projects (id, name, created_by) values (p_id, nm, me);
    insert into public.project_members (project_id, person_id, user_id, name, role) values (p_id, me, auth.uid(), share_private.txt(p_my_name, 40), 'owner');
  else
    if (select count(*) from public.projects where parent_id = p_parent and archived_at is null) >= 200 then raise exception using errcode = 'PT409', message = 'too_many'; end if;
    insert into public.projects (id, parent_id, name, created_by) values (p_id, p_parent, nm, me);
    insert into public.project_members (project_id, person_id, user_id, name, role)
      select p_id, person_id, user_id, name, 'owner' from public.project_members where project_id = p_parent and role = 'owner';
  end if;
exception when unique_violation then raise exception using errcode = 'PT409', message = 'changed';   -- the same request twice at one moment
end $$;

-- Under another parent, or out (p_parent empty). Nothing moves without p_confirm: the first call answers who would start and who
-- would stop seeing the project, who would start seeing its price, how much open work would be on nobody (unassigns) and how many open
-- invites would be cancelled (cancels), with «check»; the second sends it back, and is refused if the people have changed since.
-- Every move cancels the invites: they were given for who could see what before it, and outside a parent an invite opens the price.
create or replace function public.project_move(p_project uuid, p_parent uuid, p_confirm text default null) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare old_parent uuid; before uuid[]; after uuid[]; gain uuid[]; lost uuid[]; priced uuid[]; mark text; answer jsonb; who uuid; moves boolean;
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  if p_project is null then raise exception using errcode = 'PT422', message = 'bad_project'; end if;
  if p_project not in (select share_private.visible()) then raise exception using errcode = 'PT403', message = 'not_member'; end if;
  if p_project not in (select share_private.owned()) then raise exception using errcode = 'PT403', message = 'not_owner'; end if;
  select parent_id into old_parent from public.projects where id = p_project;
  if p_parent is not null then
    if p_parent not in (select share_private.visible()) then raise exception using errcode = 'PT403', message = 'not_member'; end if;
    if p_parent not in (select share_private.owned()) then raise exception using errcode = 'PT403', message = 'not_owner'; end if;
    if p_parent = p_project or (select parent_id from public.projects where id = p_parent) is not null
       or exists (select 1 from public.projects where parent_id = p_project) then raise exception using errcode = 'PT422', message = 'one_level'; end if;
  end if;
  -- tops first, as every other write does, so a move and an edit never wait for each other in a circle
  perform 1 from public.projects where id in (p_project, old_parent, p_parent) order by parent_id is not null, id for update;
  if old_parent is distinct from (select parent_id from public.projects where id = p_project) or p_project not in (select share_private.owned())
     or (p_parent is not null and p_parent not in (select share_private.owned())) then raise exception using errcode = 'PT409', message = 'changed'; end if;
  -- already where it was asked to go: the same confirmation, sent again
  if p_confirm is not null and old_parent is not distinct from p_parent then
    return jsonb_build_object('moved', true, 'check', p_confirm, 'gains', '[]'::jsonb, 'loses', '[]'::jsonb, 'sees_price', '[]'::jsonb, 'unassigns', 0, 'cancels', 0); end if;
  moves := old_parent is distinct from p_parent;
  if moves then
    if p_parent is not null and (select count(*) from public.projects where parent_id = p_parent and archived_at is null) >= 200
       or p_parent is null and (select count(*) from public.projects x where x.parent_id is null and x.id in (select share_private.owned())) >= 100 then
      raise exception using errcode = 'PT409', message = 'too_many'; end if;
    if exists (select 1 from public.project_members a join public.project_members b on share_private.name_key(b.name) = share_private.name_key(a.name) and b.person_id <> a.person_id
               where a.project_id = p_project and a.removed_at is null and b.project_id = p_parent and b.removed_at is null) then
      raise exception using errcode = 'PT409', message = 'name_taken'; end if;
  end if;

  select coalesce(array_agg(distinct person_id order by person_id), '{}') into before from public.project_members
    where project_id in (p_project, old_parent) and removed_at is null;
  select coalesce(array_agg(distinct person_id order by person_id), '{}') into after from public.project_members
    where project_id in (p_project, p_parent) and removed_at is null;
  if cardinality(after) > 10 then raise exception using errcode = 'PT409', message = 'full'; end if;
  gain := array(select unnest(after) except select unnest(before) order by 1);
  lost := array(select unnest(before) except select unnest(after) order by 1);
  -- the price is for the people of the top level, which changes with the move
  priced := array(select person_id from public.project_members where project_id = coalesce(p_parent, p_project) and removed_at is null
                  except select person_id from public.project_members where project_id = coalesce(old_parent, p_project) and removed_at is null order by 1);
  mark := encode(sha256(convert_to(concat_ws('|', p_project, coalesce(old_parent::text, '-'), coalesce(p_parent::text, '-'), gain::text, lost::text, priced::text), 'UTF8')), 'hex');
  answer := jsonb_build_object('moved', p_confirm is not null, 'check', mark,
    'gains', (select coalesce(jsonb_agg(name order by joined_at, person_id), '[]') from public.project_members where project_id = p_parent and person_id = any(gain) and removed_at is null),
    'loses', (select coalesce(jsonb_agg(name order by joined_at, person_id), '[]') from public.project_members where project_id = old_parent and person_id = any(lost) and removed_at is null),
    'sees_price', (select coalesce(jsonb_agg(name order by joined_at, person_id), '[]') from public.project_members where project_id = coalesce(p_parent, p_project) and person_id = any(priced) and removed_at is null),
    'unassigns', (select count(*) from public.project_items where project_id = p_project and archived_at is null and done_at is null and cardinality(assignees) > 0 and assignees <@ lost),
    'cancels', (select count(*) from public.project_invites where moves and project_id = p_project and used_at is null and revoked_at is null and expires_at > now()));
  if p_confirm is null then return answer; end if;
  if p_confirm <> mark then raise exception using errcode = 'PT409', message = 'changed'; end if;
  if not moves then return answer; end if;

  update public.projects set parent_id = p_parent, rev = rev + 1 where id = p_project;
  update public.project_invites set revoked_at = now(), email = null where project_id = p_project and used_at is null and revoked_at is null;
  foreach who in array lost loop
    perform share_private.lose(who, array[p_project], (select name from public.project_members where project_id = old_parent and person_id = who));
  end loop;
  insert into public.project_log (project_id, member_id, entity, entity_id, action, changes)
  select x.id, share_private.me(), 'project', p_project, 'update', jsonb_build_object('child', jsonb_build_array(not x.here, x.here))
  from (values (old_parent, false), (p_parent, true)) x(id, here) where x.id is not null;
  update public.projects set rev = rev + 1 where id in (old_parent, p_parent);
  return answer;
end $$;

-- «Delete» is archive, by the owner. Archiving a parent takes what is under it with it, and bringing it back brings them back.
create or replace function public.project_archive(p_project uuid, p_on boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare up uuid; me uuid := share_private.me();
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  select parent_id into up from public.projects where id = p_project;
  -- an archived project is not «visible», so the membership is read here
  if not exists (select 1 from public.project_members where project_id in (p_project, up) and user_id = auth.uid() and removed_at is null) then
    raise exception using errcode = 'PT403', message = 'not_member'; end if;
  perform share_private.lock(p_project);
  if not exists (select 1 from public.project_members where project_id in (p_project, up) and user_id = auth.uid() and removed_at is null and role = 'owner') then
    raise exception using errcode = 'PT403', message = 'not_owner'; end if;
  if up is not null and exists (select 1 from public.projects where id = up and archived_at is not null) then raise exception using errcode = 'PT409', message = 'gone'; end if;
  -- a project under a parent is not put away while someone else still has open work there
  if p_on and up is not null and exists (select 1 from public.project_items i where i.project_id = p_project and i.archived_at is null and i.done_at is null
      and exists (select 1 from share_private.people_on(p_project) x where x <> me and x = any(i.assignees))) then
    raise exception using errcode = 'PT409', message = 'has_open'; end if;
  -- what is archived does not count in the limits, so they are asked for again when it comes back
  if not p_on and exists (select 1 from public.projects where id = p_project and archived_at is not null) then
    if up is not null and (select count(*) from public.projects where parent_id = up and archived_at is null) >= 200
       or up is null and (select count(*) from public.projects x where x.parent_id is null and x.id in (select share_private.owned())) >= 100 then
      raise exception using errcode = 'PT409', message = 'too_many'; end if;
    if (select count(*) from share_private.people_on(p_project)) > 10 then raise exception using errcode = 'PT409', message = 'full'; end if;
  end if;
  update public.projects set archived_at = case when p_on then now() end where id = p_project and (archived_at is null) = p_on;
  if not found then return; end if;
  if p_on then
    update public.project_invites set revoked_at = now(), email = null where project_id in (select id from public.projects where id = p_project or parent_id = p_project)
      and used_at is null and revoked_at is null;
  end if;
  update public.projects set rev = rev + 1 where parent_id = p_project;
end $$;

-- archived projects are read by no rule, so their owner asks for them here, to bring one back
create or replace function public.project_archived() returns jsonb
language sql stable security definer set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', p.id, 'name', p.name) order by p.archived_at, p.id), '[]')
  from public.projects p join public.project_members m on m.project_id = p.id left join public.projects up on up.id = p.parent_id
  where m.user_id = (select auth.uid()) and m.removed_at is null and m.role = 'owner' and p.archived_at is not null and up.archived_at is null
$$;

-- ---------- writing: people ----------
-- One open link at a time for one project, for one person. The link is in this answer only.
create or replace function public.project_invite_create(p_project uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project, true);
  token text := replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
  until timestamptz;
begin
  update public.project_invites set revoked_at = now() where project_id = p_project and used_at is null and revoked_at is null and email is null;
  insert into public.project_invites (project_id, token_hash, created_by) values (p_project, encode(sha256(token::bytea), 'hex'), me) returning expires_at into until;
  return jsonb_build_object('token', token, 'expires_at', until);
end $$;

-- p_id empty = the open link; otherwise one invite by email
create or replace function public.project_invite_revoke(p_project uuid, p_id uuid default null) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform share_private.enter(p_project, true);
  update public.project_invites set revoked_at = now(), email = null where project_id = p_project and used_at is null and revoked_at is null
    and case when p_id is null then email is null else id = p_id end;
end $$;

-- The only thing a visitor who is not signed in can call: what the person holding the link needs to know before signing in.
-- It names the project the link is for, never what is above it.
create or replace function public.project_invite_peek(p_token text) returns jsonb
language sql stable security definer set search_path = '' as $$
  select jsonb_build_object('project', p.name, 'by', m.name, 'expires_at', i.expires_at)
  from public.project_invites i join public.projects p on p.id = i.project_id left join public.projects up on up.id = p.parent_id
    join public.project_members m on m.project_id = p.id and m.person_id = i.created_by
  where i.token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex') and i.used_at is null and i.revoked_at is null and i.expires_at > now()
    and p.archived_at is null and up.archived_at is null
$$;

-- Both ways in end here. The family is locked first, so of two people opening one link the second waits, then finds it used.
create or replace function share_private.join_project(p_invite uuid, p_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare inv public.project_invites; me uuid; nm text;
begin
  perform share_private.lock((select project_id from public.project_invites where id = p_invite));
  select i.* into inv from public.project_invites i join public.projects p on p.id = i.project_id left join public.projects up on up.id = p.parent_id
    where i.id = p_invite and i.used_at is null and i.revoked_at is null and i.expires_at > now() and p.archived_at is null and up.archived_at is null;
  if not found then raise exception using errcode = 'PT410', message = 'invite_dead'; end if;
  nm := share_private.txt(p_name, 40);
  me := share_private.person();
  if not share_private.fits(inv.project_id, me) then raise exception using errcode = 'PT409', message = 'full'; end if;
  if share_private.name_taken(inv.project_id, me, nm) then raise exception using errcode = 'PT409', message = 'name_taken'; end if;
  insert into public.project_members as x (project_id, person_id, user_id, name) values (inv.project_id, me, auth.uid(), nm)
    on conflict (project_id, person_id) do update set removed_at = null, name = excluded.name, user_id = excluded.user_id,
      joined_at = case when x.removed_at is null then x.joined_at else now() end;   -- who came back counts from now
  update public.project_invites set used_at = now(), used_by = me, email = null where id = inv.id;
  update public.project_invites set revoked_at = now(), email = null where project_id = inv.project_id and used_at is null and revoked_at is null and email = share_private.my_email();   -- the other way in
  return inv.project_id;
end $$;

create or replace function public.project_invite_accept(p_token text, p_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare inv public.project_invites;
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  select * into inv from public.project_invites where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex');
  if inv.project_id in (select share_private.visible()) then return inv.project_id; end if;   -- already in: the link stays for who it is for
  if inv.id is null then raise exception using errcode = 'PT410', message = 'invite_dead'; end if;
  return share_private.join_project(inv.id, p_name);
end $$;

-- An invite by email waits inside the page for the account with that address; no message is sent. The answer is the same whether the address
-- has an account or not, so nobody can use this to find out who has one.
create or replace function public.project_invite_email(p_project uuid, p_email text) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project, true); mail text := lower(btrim(coalesce(p_email, '')));
begin
  if length(mail) > 254 or mail !~ '^[^@[:space:][:cntrl:]]+@[^@[:space:][:cntrl:]]+[.][^@[:space:][:cntrl:]]+$' then raise exception using errcode = 'PT422', message = 'bad_email'; end if;
  if exists (select 1 from share_private.people_on(p_project) x join public.people w on w.id = x join auth.users u on u.id = w.user_id where lower(u.email) = mail) then
    raise exception using errcode = 'PT409', message = 'already_in'; end if;
  update public.project_invites set revoked_at = now(), email = null where project_id = p_project and used_at is null and revoked_at is null and (email = mail or email is not null and expires_at <= now());
  if not share_private.fits(p_project, gen_random_uuid(), true) then raise exception using errcode = 'PT409', message = 'full'; end if;
  insert into public.project_invites (project_id, email, created_by) values (p_project, mail, me);
end $$;

-- the invites waiting for whoever is signed in
create or replace function public.project_invites_mine() returns jsonb
language sql stable security definer set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', i.id, 'project', p.name, 'by', m.name, 'expires_at', i.expires_at) order by i.created_at), '[]')
  from public.project_invites i join public.projects p on p.id = i.project_id left join public.projects up on up.id = p.parent_id
    join public.project_members m on m.project_id = p.id and m.person_id = i.created_by
  where i.email = share_private.my_email() and i.used_at is null and i.revoked_at is null and i.expires_at > now() and p.archived_at is null and up.archived_at is null
$$;

create or replace function public.project_invite_answer(p_id uuid, p_yes boolean, p_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare pid uuid;
begin
  if auth.uid() is null then raise exception using errcode = 'PT401', message = 'not_signed_in'; end if;
  select i.project_id into pid from public.project_invites i where i.id = p_id and i.used_by = share_private.me() and i.project_id in (select share_private.visible());
  if p_yes and pid is not null then return pid; end if;   -- the same yes, sent again
  select i.project_id into pid from public.project_invites i where i.id = p_id and i.email = share_private.my_email();
  if pid is null then raise exception using errcode = 'PT410', message = 'invite_dead'; end if;
  if p_yes then return share_private.join_project(p_id, p_name); end if;
  perform share_private.lock(pid);           -- the project first, as every other write does
  update public.project_invites set revoked_at = now(), email = null where id = p_id and used_at is null and revoked_at is null;
  return null;
end $$;

-- The owner removes someone from this project. The answer says whether they still see it through the parent («still_sees»), and,
-- after removing from a parent, which projects under it they were added to by themselves («also_on»).
create or replace function public.project_member_remove(p_project uuid, p_person uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r text;
begin
  perform share_private.enter(p_project, true);
  select role into r from public.project_members where project_id = p_project and person_id = p_person and removed_at is null;
  if r = 'owner' then raise exception using errcode = 'PT422', message = 'owner_stays'; end if;
  if r is null then
    -- already removed: the same answer to the same request, and nothing else happens
    if exists (select 1 from public.project_members where project_id = p_project and person_id = p_person) then
      return share_private.still_on(p_project, p_person); end if;
    -- never added here by themself: on it through the parent, or a stranger
    raise exception using errcode = 'PT409', message = case when p_person in (select share_private.people_on(p_project)) then 'inherited' else 'gone' end;
  end if;
  return share_private.take_off(p_project, p_person);
end $$;

create or replace function public.project_leave(p_project uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project); r text;
begin
  select role into r from public.project_members where project_id = p_project and person_id = me and removed_at is null;
  if r is null then raise exception using errcode = 'PT409', message = 'inherited'; end if;
  if r = 'owner' then raise exception using errcode = 'PT422', message = 'owner_stays'; end if;
  return share_private.take_off(p_project, me);
end $$;

-- My own name: in a space also in everything under it, where I am one of the people too. Nobody writes another person's name.
-- No version: only I change it, so the last one counts. The same name again changes nothing.
create or replace function public.project_member_name(p_project uuid, p_name text) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project); nm text := share_private.txt(p_name, 40);
begin
  if not exists (select 1 from public.project_members where project_id = p_project and person_id = me and removed_at is null) then
    raise exception using errcode = 'PT409', message = 'inherited'; end if;   -- here through the parent: it is changed there
  if share_private.name_taken(p_project, me, nm) then raise exception using errcode = 'PT409', message = 'name_taken'; end if;
  update public.project_members set name = nm, named_at = now() where person_id = me and removed_at is null and name <> nm
    and project_id in (select id from public.projects where id = p_project or parent_id = p_project);
end $$;

-- ---------- writing: agreements ----------
-- The first day of the current agreement splits the delivered videos: from it on they are this one's (empty here), before it they are the
-- last closed agreement's that had started by then. So a renewal may be written late, or before its first day while the old one still runs.
create or replace function share_private.closed_deal(p_project uuid, p_day date) returns uuid
language sql stable security definer set search_path = '' as $$
  select d.id from public.project_deals d where d.project_id = p_project and d.archived_at is not null and d.starts_on <= p_day
    and p_day < (select c.starts_on from public.project_deals c where c.project_id = p_project and c.archived_at is null)
  order by d.archived_at desc limit 1   -- not the latest first day: that may be one written by mistake and replaced
$$;

-- By the people of the top level only: who is on one project under a parent reads the agreement, without its price.
-- p_version empty = a new agreement; then p_replaces names the current one the person was looking at (empty when there was none).
-- Whoever saves has agreed to what they wrote; the others agree to that version.
create or replace function public.project_deal_save(p_project uuid, p_id uuid, p_count int, p_starts date, p_ends date,
  p_price numeric default null, p_currency text default null, p_terms text default '', p_link text default '', p_version int default null, p_replaces uuid default null) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project); d public.project_deals; pr public.project_prices; cur uuid; moved boolean := false;
  tr text := btrim(coalesce(p_terms, '')); ln text := btrim(coalesce(p_link, '')); v int := 1;
begin
  if p_project not in (select share_private.rooted()) then raise exception using errcode = 'PT403', message = 'not_yours'; end if;
  if p_version is null then
    if exists (select 1 from public.project_deals x join public.project_prices y on y.deal_id = x.id where x.id = p_id and x.project_id = p_project and x.archived_at is null
      and (x.count, x.starts_on, x.ends_on, x.terms, x.link, y.price, y.currency) is not distinct from (p_count, p_starts, p_ends, tr, ln, p_price::numeric(12,2), p_currency)) then return; end if;
    select id into cur from public.project_deals where project_id = p_project and archived_at is null;
    if cur is distinct from p_replaces or exists (select 1 from public.project_deals where id = p_id) then raise exception using errcode = 'PT409', message = 'changed'; end if;
    moved := true;
    if cur is not null then
      update public.project_deals set archived_at = now() where id = cur;
    end if;
    insert into public.project_deals (id, project_id, count, starts_on, ends_on, terms, link, created_by) values (p_id, p_project, p_count, p_starts, p_ends, tr, ln, me);
    insert into public.project_prices (deal_id, project_id, price, currency) values (p_id, p_project, p_price, p_currency);
  else
    select * into d from public.project_deals where id = p_id and project_id = p_project and archived_at is null and version = p_version;
    if not found then raise exception using errcode = 'PT409', message = 'changed'; end if;
    select * into pr from public.project_prices where deal_id = p_id;
    if (d.count, d.starts_on, d.ends_on, d.terms, d.link, pr.price, pr.currency) is not distinct from (p_count, p_starts, p_ends, tr, ln, p_price::numeric(12,2), p_currency) then return; end if;
    v := d.version + 1; moved := d.starts_on <> p_starts;
    update public.project_deals set count = p_count, starts_on = p_starts, ends_on = p_ends, terms = tr, link = ln, version = v where id = p_id;
    update public.project_prices set price = p_price, currency = p_currency where deal_id = p_id;
  end if;
  -- the first day has moved, so the delivered videos are split again, whichever agreement held them
  if moved then
    update public.project_items i set deal_id = share_private.closed_deal(p_project, i.done_on)
      where i.project_id = p_project and i.stage = 'delivered' and i.archived_at is null and i.deal_id is distinct from share_private.closed_deal(p_project, i.done_on);
  end if;
  insert into public.project_approvals (deal_id, project_id, person_id, version) values (p_id, p_project, me, v);
exception when check_violation or not_null_violation or numeric_value_out_of_range then raise exception using errcode = 'PT422', message = 'bad_deal';
end $$;

create or replace function public.project_deal_approve(p_project uuid, p_id uuid, p_version int) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project);
begin
  if p_project not in (select share_private.rooted()) then raise exception using errcode = 'PT403', message = 'not_yours'; end if;
  perform 1 from public.project_deals where id = p_id and project_id = p_project and version = p_version and archived_at is null;
  if not found then raise exception using errcode = 'PT409', message = 'changed'; end if;
  insert into public.project_approvals (deal_id, project_id, person_id, version) values (p_id, p_project, me, p_version) on conflict do nothing;
end $$;

-- ---------- writing: videos and tasks ----------
create or replace function public.project_item_save(p_project uuid, p_id uuid, p_kind text, p_title text, p_assignees uuid[], p_due date default null, p_rev int default null) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project); i public.project_items; who uuid[]; t text := share_private.txt(p_title, 200);
begin
  who := array(select x from share_private.people_on(p_project) x where x = any(p_assignees) order by x);
  if p_assignees is null or cardinality(who) <> (select count(distinct x) from unnest(p_assignees) x) then raise exception using errcode = 'PT422', message = 'bad_who'; end if;
  if p_rev is null then
    if exists (select 1 from public.project_items where id = p_id and project_id = p_project and archived_at is null
      and (kind, title, assignees, due_on) is not distinct from (p_kind, t, who, p_due)) then return; end if;
    if exists (select 1 from public.project_items where id = p_id) then raise exception using errcode = 'PT409', message = 'changed'; end if;
    if (select count(*) from public.project_items where project_id = p_project and archived_at is null) >= 3000 then raise exception using errcode = 'PT409', message = 'too_many'; end if;
    insert into public.project_items (id, project_id, kind, title, assignees, due_on, created_by) values (p_id, p_project, p_kind, t, who, p_due, me);
  else
    i := share_private.item(p_project, p_id, me);
    if i.rev <> p_rev or i.archived_at is not null then raise exception using errcode = 'PT409', message = 'changed'; end if;
    if p_kind is distinct from i.kind then raise exception using errcode = 'PT422', message = 'bad_item'; end if;
    update public.project_items set title = t, assignees = who, due_on = p_due, rev = rev + 1 where id = p_id;
  end if;
exception when check_violation or not_null_violation then raise exception using errcode = 'PT422', message = 'bad_item';
end $$;

-- p_from is the stage the person was looking at, so two people never move an item past each other. Already there = nothing to do.
create or replace function public.project_item_stage(p_project uuid, p_id uuid, p_from text, p_to text) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project); i public.project_items := share_private.item(p_project, p_id, me); fin boolean := p_to in ('delivered','done');
  today date := (now() at time zone 'Africa/Cairo')::date;
begin
  if i.archived_at is not null then raise exception using errcode = 'PT409', message = 'gone'; end if;
  if i.stage = p_to then return; end if;
  if i.stage is distinct from p_from then raise exception using errcode = 'PT409', message = 'changed'; end if;
  update public.project_items set stage = p_to, rev = rev + 1, deal_id = case when p_to = 'delivered' then share_private.closed_deal(p_project, today) end,
    done_at = case when fin then now() end, done_on = case when fin then today end, done_by = case when fin then me end
    where id = p_id;
exception when check_violation or not_null_violation then raise exception using errcode = 'PT422', message = 'bad_stage';
end $$;

-- «Delete» is archive. A finished item has to be reopened first, so a delivery never leaves the counter unseen.
create or replace function public.project_item_archive(p_project uuid, p_id uuid, p_on boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := share_private.enter(p_project); i public.project_items := share_private.item(p_project, p_id, me);
begin
  if p_on and i.done_at is not null then raise exception using errcode = 'PT409', message = 'finished'; end if;
  if not p_on and i.archived_at is not null and (select count(*) from public.project_items where project_id = p_project and archived_at is null) >= 3000 then
    raise exception using errcode = 'PT409', message = 'too_many'; end if;
  update public.project_items set archived_at = case when p_on then now() end, rev = rev + 1 where id = p_id and (archived_at is null) = p_on;
end $$;

-- ---------- who may call what ----------
revoke execute on all functions in schema share_private from public, anon, authenticated;
grant execute on function share_private.me(), share_private.visible(), share_private.rooted(), share_private.owned(),
  share_private.parent_of(uuid), share_private.roster(uuid) to authenticated;
do $$
declare f regprocedure;
begin
  for f in select p.oid from pg_catalog.pg_proc p join pg_catalog.pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname like 'project\_%' loop
    execute format('revoke execute on function %s from public, anon, authenticated', f);
    execute format('grant execute on function %s to authenticated', f);
  end loop;
end $$;
grant execute on function public.project_invite_peek(text) to anon;
