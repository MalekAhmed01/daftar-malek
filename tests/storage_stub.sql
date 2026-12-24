-- What supabase/beta/storage.sql needs from Supabase Storage, for the tests' own Postgres: the two tables, their grants, row security and the
-- trigger that refuses a delete in SQL. Copied by hand from github.com/supabase/storage, migrations/tenant (2, 3, 7, 8, 13, 14, 16, 18, 46, 55, 82; read
-- 24 Dec 2026), without what is not used here. The real tables belong to supabase_storage_admin. There is no Storage server behind them.
create schema storage;
grant usage on schema storage to anon, authenticated, service_role;
create table storage.buckets (id text primary key, name text not null unique, owner uuid, created_at timestamptz default now(), updated_at timestamptz default now(),
  public boolean default false, file_size_limit bigint, allowed_mime_types text[], owner_id text);
create table storage.objects (id uuid primary key default gen_random_uuid(), bucket_id text references storage.buckets (id), name text, owner uuid,
  created_at timestamptz default now(), updated_at timestamptz default now(), last_accessed_at timestamptz default now(), metadata jsonb,
  path_tokens text[] generated always as (string_to_array(name, '/')) stored, version text, owner_id text);
create unique index bucketid_objname on storage.objects (bucket_id, name);
grant all on storage.buckets, storage.objects to anon, authenticated, service_role;
alter table storage.buckets enable row level security;
alter table storage.objects enable row level security;
create function storage.foldername(name text) returns text[] language sql immutable parallel safe as
  $$ select (string_to_array(name, '/'))[1 : array_length(string_to_array(name, '/'), 1) - 1] $$;
create function storage.protect_delete() returns trigger language plpgsql as $$
begin
  if coalesce(current_setting('storage.allow_delete_query', true), 'false') != 'true' then
    raise exception 'Direct deletion from storage tables is not allowed. Use the Storage API instead.' using errcode = '42501';
  end if;
  return null;
end; $$;
create trigger protect_objects_delete before delete on storage.objects for each statement execute function storage.protect_delete();
