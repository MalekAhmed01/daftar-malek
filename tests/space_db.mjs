// A real Postgres (PGlite, in this process) with Supabase's roles, auth.uid() and default privileges, then the schema files given as
// arguments. The tests talk to it one JSON line at a time (see space_db.py), so row level security and the write functions run for
// real and are not imitated. Nothing leaves the machine.
//   node space_db.mjs ../supabase/beta/schema.sql ../supabase/space/schema.sql
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";
import { pathToFileURL, fileURLToPath } from "node:url";
const req = createRequire(fileURLToPath(new URL("./npmm/", import.meta.url)));
const { PGlite } = await import(pathToFileURL(req.resolve("@electric-sql/pglite")).href);
const db = new PGlite();
// Supabase grants everything in "public" to these roles by default, so a table that forgets its revoke must fail here too
await db.exec(`
  create role anon nologin; create role authenticated nologin; create role service_role nologin bypassrls;
  create schema auth; grant usage on schema auth to anon, authenticated, service_role;
  create table auth.users (id uuid primary key, instance_id uuid, aud text, role text, email text, raw_app_meta_data jsonb,
    raw_user_meta_data jsonb, email_confirmed_at timestamptz, created_at timestamptz, updated_at timestamptz);
  create function auth.uid() returns uuid language sql stable as
    $$ select (nullif(current_setting('request.jwt.claims', true), '')::json ->> 'sub')::uuid $$;
  grant usage on schema public to anon, authenticated, service_role;
  alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
  alter default privileges in schema public grant all on sequences to anon, authenticated, service_role;
  alter default privileges in schema public grant all on functions to anon, authenticated, service_role;`);
for (const f of process.argv.slice(2)) await db.exec(readFileSync(f, "utf8"));

// the HTTP status PostgREST answers with for a database error
function status(code, uid) {
  if (/^PT\d{3}$/.test(code)) return Number(code.slice(2));
  if (code === "42501") return uid ? 403 : 401;
  if (code === "23505" || code === "23503") return 409;
  if (code === "42883") return 404;
  return 400;
}
async function as(uid, run) {
  return db.transaction(async tx => {
    await tx.query("select set_config('request.jwt.claims', $1, true)", [uid ? JSON.stringify({ sub: uid, role: "authenticated" }) : ""]);
    await tx.exec("set local role " + (uid ? "authenticated" : "anon"));
    return run(tx);
  });
}
const ops = {
  user: async m => { await db.query("insert into auth.users (id, email, email_confirmed_at) values ($1, $2, now())", [m.uid, m.email]); return null; },
  // what the page does: POST /rest/v1/rpc/<fn>
  rpc: m => as(m.uid, async tx => {
    const keys = Object.keys(m.args || {});
    if (![m.fn, ...keys].every(k => /^[a-z_]+$/.test(k))) throw Object.assign(new Error("bad name"), { code: "42883" });
    const r = await tx.query(`select public.${m.fn}(${keys.map((k, i) => `${k} => $${i + 1}`).join(", ")}) as v`, keys.map(k => m.args[k]));
    return r.rows[0].v;
  }),
  // any statement as a signed-in user (or a visitor), to try the tables directly
  sql: m => as(m.uid, async tx => { const r = await tx.query(m.sql); return { rows: r.rows, n: r.affectedRows }; }),
  // the project owner in the SQL editor: used to look at the result, and to run rls_test.sql
  admin: async m => { const r = await db.exec(m.sql); const l = r[r.length - 1]; return { rows: l ? l.rows : [], n: l ? l.affectedRows : 0 }; },
};
console.log(JSON.stringify({ ready: true }));
for await (const line of createInterface({ input: process.stdin })) {
  const m = JSON.parse(line); let out;
  try { out = { status: 200, body: await ops[m.op](m) }; }
  catch (e) { out = { status: status(e.code || "", m.uid), body: { code: e.code, message: e.message } }; }
  console.log(JSON.stringify(out));
}
process.exit(0);
