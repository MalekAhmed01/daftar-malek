-- Daftar beta: run in Supabase > SQL Editor (project daftar-beta). Safe to run again on a project that has data, and it MUST be run
-- again whenever this file changes: merging a pull request does not touch the database. Nothing here deletes or rewrites rows.
-- One generic table: every collection of the app (tasks, notes, routine, ...) is a set of rows (user_id, col, id, data).
-- Row Level Security: a signed-in user can only see and change their own rows. Nobody who is not signed in can do anything.
--
-- REQUIRED DASHBOARD SETTING (review 1.3): Authentication > Sign In / Providers > User Signups > turn OFF "Allow new users to sign up".
-- It is ON by default in a new project. Every policy below trusts the whole "authenticated" role, and the project URL and the
-- publishable key are public in beta/index.html, so with sign-ups on anyone can call /auth/v1/signup, become "authenticated",
-- fill these tables and use the shared assistant quota. Accounts are made by the owner only (Authentication > Users > Add user).
-- Nothing in this file can enforce that setting: rls_test.sql starts with the command that checks it. Check it again after
-- any change in the Authentication settings.

create table if not exists public.docs (
  user_id    uuid        not null default auth.uid() references auth.users(id) on delete cascade,
  col        text        not null check (length(col) between 1 and 40),
  id         text        not null check (length(id) between 1 and 80),
  data       jsonb       not null,
  updated_at timestamptz not null default now(),
  primary key (user_id, col, id)
);

alter table public.docs enable row level security;
revoke all on public.docs from anon, public, authenticated;   -- also what Supabase grants by default (truncate, references, trigger)
grant select, insert, update, delete on public.docs to authenticated;

drop policy if exists docs_select on public.docs;
drop policy if exists docs_insert on public.docs;
drop policy if exists docs_update on public.docs;
drop policy if exists docs_delete on public.docs;
create policy docs_select on public.docs for select to authenticated using (user_id = (select auth.uid()));
create policy docs_insert on public.docs for insert to authenticated with check (user_id = (select auth.uid()));
create policy docs_update on public.docs for update to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy docs_delete on public.docs for delete to authenticated using (user_id = (select auth.uid()));

-- Size limit (review 1.3): one row holds at most 256 KB of JSON, so one account cannot fill the free project with a few huge rows.
-- The notebook's own rows are far smaller (a task is under 1 KB, a long video script a few tens of KB). "not valid" means: checked on
-- every new write, rows already in the table are not re-checked, so this is safe to run on a table that has data.
-- The page names a row that is refused here and keeps it in the browser until it is shortened; the other rows go on saving.
-- There is no limit on the NUMBER of rows per account yet: that needs a trigger and a number the owner chooses.
alter table public.docs drop constraint if exists docs_data_size;
alter table public.docs add constraint docs_data_size check (octet_length(data::text) <= 262144) not valid;

-- updated_at is the server's: the page's minute check downloads only rows whose stamp changed, so a row edited by hand in the
-- Table Editor, or by a device with a wrong clock, must get a new stamp too.
create or replace function public.docs_touch()
returns trigger
language plpgsql
set search_path = ''
as $$ begin new.updated_at := clock_timestamp(); return new; end; $$;
revoke all on function public.docs_touch() from public, anon, authenticated;   -- only the trigger runs it
drop trigger if exists docs_touch on public.docs;
create trigger docs_touch before insert or update on public.docs for each row execute function public.docs_touch();

-- Feedback from testers: they can write and read their own; Malek reads everything from Table Editor.
create table if not exists public.feedback (
  id         bigint generated always as identity primary key,
  user_id    uuid        not null default auth.uid() references auth.users(id) on delete cascade,
  email      text,
  message    text        not null check (length(message) between 1 and 2000),
  page       text,
  created_at timestamptz not null default now()
);

alter table public.feedback enable row level security;
revoke all on public.feedback from anon, public, authenticated;
grant select, insert on public.feedback to authenticated;

drop policy if exists feedback_select on public.feedback;
drop policy if exists feedback_insert on public.feedback;
create policy feedback_select on public.feedback for select to authenticated using (user_id = (select auth.uid()));
create policy feedback_insert on public.feedback for insert to authenticated with check (user_id = (select auth.uid()));

-- Length limits on the two free-text columns the page fills by itself (review 1.3). The page sends the account email and
-- "view | width x height". The email is whatever the client sends: it is not checked against the account, user_id is the real sender.
alter table public.feedback drop constraint if exists feedback_email_len;
alter table public.feedback add constraint feedback_email_len check (email is null or length(email) <= 320) not valid;
alter table public.feedback drop constraint if exists feedback_page_len;
alter table public.feedback add constraint feedback_page_len check (page is null or length(page) <= 200) not valid;

-- "Delete my account": removes the signed-in user; rows in docs and feedback go with it (on delete cascade). Files do not (storage.sql): SQL
-- cannot delete their bytes, and without the account nobody could reach them. So the files are deleted first, through the Storage API.
create or replace function public.delete_my_account()
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if auth.uid() is null then raise exception 'not signed in'; end if;
  if exists (select 1 from storage.objects where bucket_id = 'notebook' and starts_with(name, auth.uid()::text || '/')) then raise exception 'files_left'; end if;
  -- with the shared space installed, its projects are locked before the account's row (supabase/space/schema.sql)
  if to_regprocedure('share_private.leaving(uuid)') is not null then execute 'select share_private.leaving($1)' using auth.uid(); end if;
  delete from auth.users where id = auth.uid();
end;
$$;
revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;
