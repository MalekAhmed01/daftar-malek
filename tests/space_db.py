"""The shared space's database for tests: the real schema files in a real Postgres (space_db.mjs), one per test, in memory."""
import json, os, subprocess, uuid
S = os.path.dirname(os.path.abspath(__file__))

class Refused(Exception):
    def __init__(self, status, body):
        super().__init__(f"{status} {body.get('message')}"); self.status = status; self.message = body.get("message") or ""

class SpaceDB:
    def __init__(self, *files):
        """files: SQL files to load after the shared ones"""
        self.p = subprocess.Popen(["node", f"{S}/space_db.mjs", f"{S}/storage_stub.sql", f"{S}/../supabase/beta/schema.sql", f"{S}/../supabase/space/schema.sql", *files],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf8")
        if not self.p.stdout.readline(): raise RuntimeError("space_db.mjs did not start (is @electric-sql/pglite in tests/npmm? see docs/development.md)")
    def ask(self, **m):
        """(status, body), like the HTTP answer"""
        self.p.stdin.write(json.dumps(m) + "\n"); self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline()); return r["status"], r["body"]
    def _do(self, **m):
        st, body = self.ask(**m)
        if st != 200: raise Refused(st, body)
        return body
    def user(self, email):
        uid = str(uuid.uuid4()); self._do(op="user", uid=uid, email=email); return uid
    def rpc(self, uid, fn, **args): return self._do(op="rpc", uid=uid, fn=fn, args=args)
    def sql(self, uid, sql): return self._do(op="sql", uid=uid, sql=sql)
    def admin(self, sql): return self._do(op="admin", sql=sql)
    def close(self): self.p.stdin.close(); self.p.wait(5)
