-- Daftar beta: run ONCE in Supabase > SQL Editor (project daftar-beta).
-- One generic table: every collection of the app (tasks, notes, routine, ...) is a set of rows (user_id, col, id, data).
-- Row Level Security: a signed-in user can only see and change their own rows. Nobody who is not signed in can do anything.

create table if not exists public.docs (
  user_id    uuid        not null default auth.uid() references auth.users(id) on delete cascade,
  col        text        not null check (length(col) between 1 and 40),
  id         text        not null check (length(id) between 1 and 80),
  data       jsonb       not null,
  updated_at timestamptz not null default now(),
  primary key (user_id, col, id)
);

alter table public.docs enable row level security;
revoke all on public.docs from anon, public;
grant select, insert, update, delete on public.docs to authenticated;

drop policy if exists docs_select on public.docs;
drop policy if exists docs_insert on public.docs;
drop policy if exists docs_update on public.docs;
drop policy if exists docs_delete on public.docs;
create policy docs_select on public.docs for select to authenticated using (user_id = (select auth.uid()));
create policy docs_insert on public.docs for insert to authenticated with check (user_id = (select auth.uid()));
create policy docs_update on public.docs for update to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy docs_delete on public.docs for delete to authenticated using (user_id = (select auth.uid()));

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
revoke all on public.feedback from anon, public;
grant select, insert on public.feedback to authenticated;

drop policy if exists feedback_select on public.feedback;
drop policy if exists feedback_insert on public.feedback;
create policy feedback_select on public.feedback for select to authenticated using (user_id = (select auth.uid()));
create policy feedback_insert on public.feedback for insert to authenticated with check (user_id = (select auth.uid()));

-- "Delete my account": removes the signed-in user; rows in docs and feedback go with it (on delete cascade).
create or replace function public.delete_my_account()
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if auth.uid() is null then raise exception 'not signed in'; end if;
  delete from auth.users where id = auth.uid();
end;
$$;
revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;
