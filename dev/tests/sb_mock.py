# A fake Supabase (auth + the docs/feedback tables with the same per-user rule as beta/schema.sql), served through Playwright routes.
import json, time, uuid, re
import testclock  # the browsers run on the fixed test clock, so token expiry must too
from urllib.parse import urlsplit, parse_qs

CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "GET,POST,PUT,DELETE,OPTIONS", "access-control-expose-headers": "*"}

class FakeSupabase:
    def __init__(self, key):
        self.key = key
        self.users = {}        # email -> {id, password}
        self.access = {}       # token -> uid
        self.refresh = {}      # token -> uid
        self.docs = {}         # (uid, col, id) -> data
        self.feedback = []
        self.log = []          # (method, path)
        self.n = 0
        self.t0 = time.time()   # real seconds since the mock started are added to the fixed clock
        self.refresh_calls = 0
        self.offline = False
        self.fail_rebase = False   # GET docs?id=in.(...) answers 500
        self.fail_post = False     # POST docs answers 500
        self.fail_delete = False   # rpc/delete_my_account answers 500

    def add_user(self, email, password):
        uid = str(uuid.uuid4()); self.users[email] = {"id": uid, "password": password}; return uid

    def _session(self, uid, email):
        self.n += 1
        at, rt = f"at-{uid}-{self.n}", f"rt-{uid}-{self.n}"
        self.access[at] = uid; self.refresh[rt] = uid
        return {"access_token": at, "refresh_token": rt, "token_type": "bearer", "expires_in": 3600, "expires_at": int(testclock.noon().timestamp()) + 3600 + int(time.time() - self.t0), "user": {"id": uid, "email": email}}

    def rows_of(self, uid, col=None):
        return {k[2]: v for k, v in self.docs.items() if k[0] == uid and (col is None or k[1] == col)}

    def revoke_refresh(self): self.refresh.clear()
    def expire_access(self): self.access.clear()

    def handle(self, route):
        req = route.request
        if self.offline: route.abort("internetdisconnected"); return
        u = urlsplit(req.url); q = parse_qs(u.query); m = req.method
        def out(status, body=None):
            hdr = dict(CORS); hdr["content-type"] = "application/json"
            route.fulfill(status=status, headers=hdr, body="" if body is None else json.dumps(body))
        if m == "OPTIONS": route.fulfill(status=204, headers=CORS, body=""); return
        self.log.append((m, u.path))
        if req.headers.get("apikey") != self.key: return out(401, {"message": "No API key"})
        body = None
        if req.post_data:
            try: body = json.loads(req.post_data)
            except Exception: body = None
        # ----- auth
        if u.path == "/auth/v1/token":
            gt = q.get("grant_type", [""])[0]
            if gt == "password":
                us = self.users.get(body.get("email"))
                if not us or us["password"] != body.get("password"): return out(400, {"error_code": "invalid_credentials", "msg": "Invalid login credentials"})
                return out(200, self._session(us["id"], body["email"]))
            if gt == "refresh_token":
                self.refresh_calls += 1
                uid = self.refresh.pop(body.get("refresh_token"), None)
                if not uid: return out(400, {"error_code": "refresh_token_not_found"})
                email = next(e for e, x in self.users.items() if x["id"] == uid)
                return out(200, self._session(uid, email))
        uid = self.access.get((req.headers.get("authorization") or "").replace("Bearer ", ""))
        if u.path == "/auth/v1/user" and m == "PUT":
            if not uid: return out(401, {"msg": "bad jwt"})
            email = next(e for e, x in self.users.items() if x["id"] == uid)
            self.users[email]["password"] = body["password"]; return out(200, {"id": uid, "email": email})
        # ----- rest
        if u.path.startswith("/rest/v1/"):
            if not uid: return out(401, {"message": "JWT expired"})
            t = u.path[len("/rest/v1/"):]
            if t == "docs" and m == "GET" and self.fail_rebase and "id" in q: return out(500, {"message": "rebase boom"})
            if t == "docs" and m == "POST" and self.fail_post: return out(500, {"message": "post boom"})
            if t == "docs" and m == "GET":
                col = q.get("col", [None])[0]; col = col[3:] if col else None
                want = set(re.findall(r'"([^"]*)"', q["id"][0])) if "id" in q else None
                rows = sorted(((k[1], k[2], v) for k, v in self.docs.items() if k[0] == uid and (col is None or k[1] == col) and (want is None or k[2] in want)), key=lambda r: (r[0], r[1]))
                lim = int(q.get("limit", ["1000"])[0]); off = int(q.get("offset", ["0"])[0])
                return out(200, [{"col": c, "id": i, "data": d} for c, i, d in rows[off:off + lim]])
            if t == "docs" and m == "POST":
                for r in body:
                    if r.get("user_id") != uid: return out(403, {"message": "new row violates row-level security policy"})
                keep = "ignore-duplicates" in (route.request.headers.get("prefer") or "")
                for r in body:
                    if keep and (uid, r["col"], r["id"]) in self.docs: continue
                    self.docs[(uid, r["col"], r["id"])] = r["data"]
                return out(201)
            if t == "docs" and m == "DELETE":
                col = q["col"][0][3:]; ids = re.findall(r'"([^"]*)"', q["id"][0])
                for i in ids: self.docs.pop((uid, col, i), None)
                return out(204)
            if t == "feedback" and m == "POST":
                self.feedback.append({"user_id": uid, **body}); return out(201)
            if t == "rpc/delete_my_account" and m == "POST" and self.fail_delete: return out(500, {"message": "delete boom"})
            if t == "rpc/delete_my_account" and m == "POST":
                self.users = {e: x for e, x in self.users.items() if x["id"] != uid}
                self.docs = {k: v for k, v in self.docs.items() if k[0] != uid}
                self.feedback = [f for f in self.feedback if f["user_id"] != uid]
                return out(204)
        return out(404, {"message": "unhandled " + m + " " + u.path})
