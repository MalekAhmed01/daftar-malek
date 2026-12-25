# A fake Supabase (auth + the docs/feedback tables with the same per-user rule as beta/schema.sql), served through Playwright routes.
import json, time, uuid, re
import testclock  # the browsers run on the fixed test clock, so token expiry must too
from urllib.parse import urlsplit, parse_qs, unquote

CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS", "access-control-expose-headers": "Content-Encoding, Content-Location, Content-Range, Content-Type, Date, Location, Server, Transfer-Encoding, Range-Unit"}   # PostgREST's list: no Retry-After, so a test that wants it readable exposes it itself

def unstorable(v):
    """what the real server refuses, checked on Postgres 17 + PostgREST 12: half an emoji (the body is not valid JSON) or a NUL character, in a value or a key"""
    t = json.dumps(v, ensure_ascii=False)
    if re.search("[\ud800-\udfff]", t): return {"code": "PGRST102", "details": None, "hint": None, "message": "Empty or invalid json"}
    if "\\u0000" in t: return {"code": "22P05", "details": "\\u0000 cannot be converted to text.", "hint": None, "message": "unsupported Unicode escape sequence"}

class FakeSupabase:
    def __init__(self, key):
        self.key = key
        self.users = {}        # email -> {id, password}
        self.access = {}       # token -> uid
        self.refresh = {}      # token -> uid
        self.docs = {}         # (uid, col, id) -> data
        self.stamp = {}        # (uid, col, id) -> updated_at (set on every write through the API, and by put())
        self.sid = {}          # access or refresh token -> session number (one per sign-in; a refresh stays in the same session)
        self.reqs = []         # (method, path, raw query) of every request, for tests that count what was downloaded
        self.feedback = []
        self.log = []          # (method, path)
        self.n = 0
        self.t0 = time.time()   # real seconds since the mock started are added to the fixed clock
        self.refresh_calls = 0
        self.lasts = 3600      # expires_in of a session, in seconds
        self.offline = False
        self.fail_rebase = False   # GET docs?id=in.(...) answers 500
        self.fail_post = False     # POST docs answers 500
        self.fail_patch = set()    # ids of rows whose PATCH answers 500
        self.refuse = set()        # ids of rows refused for their text whatever it is (22P05), like unstorable()
        self.forced = []           # [status, collection, times]: the next saves of that collection get this status
        self.fail_logout = False   # /auth/v1/logout answers 500
        self.bad_400 = False       # POST docs answers a 400 that is not about one row
        self.max_row = None        # docs_data_size in schema.sql: a request holding a longer row is refused as a whole (400, 23514)
        self.fail_delete = False   # rpc/delete_my_account answers 500
        self.limit = None          # (status, headers): the answer to every request while it is set, e.g. (429, {"retry-after": "120", "access-control-expose-headers": "Retry-After"})
        self.files = {}            # "<uid>/<path>" -> {body, type, at, id}: the bucket of storage.sql
        self.bucket = True         # False: storage.sql was never run
        self.max_file = 20971520   # its file_size_limit
        self.no_bytes = set()      # names that are in the list while their contents are lost
        self.hold = None           # f(method, path, query) -> True: the request gets no answer until release()
        self.held = []

    def add_user(self, email, password):
        uid = str(uuid.uuid4()); self.users[email] = {"id": uid, "password": password}; return uid

    def _session(self, uid, email, sid=None):
        self.n += 1
        at, rt = f"at-{uid}-{self.n}", f"rt-{uid}-{self.n}"
        self.access[at] = uid; self.refresh[rt] = uid
        self.sid[at] = self.sid[rt] = sid or self.n
        return {"access_token": at, "refresh_token": rt, "token_type": "bearer", "expires_in": self.lasts, "expires_at": int(testclock.noon().timestamp()) + 3600 + int(time.time() - self.t0), "user": {"id": uid, "email": email}}

    def rows_of(self, uid, col=None):
        return {k[2]: v for k, v in self.docs.items() if k[0] == uid and (col is None or k[1] == col)}

    def _stamp(self):
        self.n += 1; return "2026-01-01T00:00:00.%06d+00:00" % self.n
    def put(self, uid, col, id, data):
        """a write from "another device": the row and a new updated_at"""
        self.docs[(uid, col, id)] = data; self.stamp[(uid, col, id)] = self._stamp()
    def drop(self, uid, col, id):
        self.docs.pop((uid, col, id), None); self.stamp.pop((uid, col, id), None)
    def put_file(self, uid, path, body, type="application/octet-stream"):
        self.no_bytes.discard(uid + "/" + path)
        self.files[uid + "/" + path] = {"body": body, "type": type, "at": self._stamp(), "id": str(uuid.uuid4())}
    def files_of(self, uid):
        return {k[len(uid) + 1:]: v["body"] for k, v in self.files.items() if k.startswith(uid + "/")}
    def sessions_of(self, uid):
        return {self.sid[t] for t, u in self.refresh.items() if u == uid}

    def release(self):
        """answer the held requests now, in the order they came; one the page has given up on is not carried out"""
        held, self.held, self.hold = self.held, [], None
        for r in held:
            if r.request.failure is None: self.handle(r)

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
        if self.hold and self.hold(m, u.path, u.query): self.held.append(route); return
        self.log.append((m, u.path)); self.reqs.append((m, u.path, u.query))
        if self.limit: route.fulfill(status=self.limit[0], headers={**CORS, "content-type": "application/json", **self.limit[1]}, body='{"message":"limited"}'); return
        if req.headers.get("apikey") != self.key: return out(401, {"message": "No API key"})
        if u.path.startswith("/storage/v1/object/"): return self.storage(route, m, unquote(u.path[len("/storage/v1/object/"):]), out)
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
                return out(200, self._session(uid, email, self.sid.get(body.get("refresh_token"))))
        bearer = (req.headers.get("authorization") or "").replace("Bearer ", "")
        uid = self.access.get(bearer)
        if u.path == "/auth/v1/logout" and m == "POST":
            # scope=local: this session; others: every other session of the user; global (the default): all of them.
            # Like the real server it ends the refresh tokens only: an access token already given out works until it runs out (about
            # an hour). A test that needs "an hour later" calls expire_access().
            if self.fail_logout: return out(500, {"msg": "logout boom"})
            if not uid: return out(401, {"msg": "bad jwt"})
            scope = q.get("scope", ["global"])[0]; mine = self.sid.get(bearer)
            gone = lambda t: scope == "global" or (self.sid.get(t) == mine) == (scope == "local")
            self.refresh = {t: x for t, x in self.refresh.items() if x != uid or not gone(t)}
            return out(204)
        if u.path == "/auth/v1/user" and m == "PUT":
            if not uid: return out(401, {"msg": "bad jwt"})
            email = next(e for e, x in self.users.items() if x["id"] == uid)
            self.users[email]["password"] = body["password"]; return out(200, {"id": uid, "email": email})
        # ----- rest
        if u.path.startswith("/rest/v1/"):
            if not uid: return out(401, {"message": "JWT expired"})
            t = u.path[len("/rest/v1/"):]
            if t == "docs" and m in ("POST", "PATCH"):
                cols = {r["col"] for r in body} if m == "POST" else {q["col"][0][3:]}
                for f in self.forced:
                    if f[1] in cols and f[2] > 0: f[2] -= 1; return out(f[0], {"message": "forced by the test"})
            if t == "docs" and m == "GET" and self.fail_rebase and "id" in q: return out(500, {"message": "rebase boom"})
            if t == "docs" and m == "POST" and self.fail_post: return out(500, {"message": "post boom"})
            if t == "docs" and m == "GET":
                col = q.get("col", [None])[0]; col = col[3:] if col else None
                want = set(re.findall(r'"([^"]*)"', q["id"][0])) if "id" in q else None
                rows = sorted(((k[1], k[2], v) for k, v in self.docs.items() if k[0] == uid and (col is None or k[1] == col) and (want is None or k[2] in want)), key=lambda r: (r[0], r[1]))
                lim = int(q.get("limit", ["1000"])[0]); off = int(q.get("offset", ["0"])[0])
                sel = q.get("select", ["col,id,data"])[0].split(",")
                full = [{"col": c, "id": i, "data": d, "updated_at": self.stamp.get((uid, c, i), "1970-01-01T00:00:00+00:00")} for c, i, d in rows[off:off + lim]]
                return out(200, [{k: r[k] for k in sel} for r in full])
            if t == "docs" and m == "POST":
                for r in body:
                    if r.get("user_id") != uid: return out(403, {"message": "new row violates row-level security policy"})
                if self.bad_400: return out(400, {"code": "PGRST204", "message": "Could not find a column in the schema cache"})
                if self.max_row and any(len(json.dumps(r["data"], ensure_ascii=False).encode()) > self.max_row for r in body):
                    return out(400, {"code": "23514", "message": 'new row for relation "docs" violates check constraint "docs_data_size"'})
                bad = next(filter(None, (unstorable("\0" if r["id"] in self.refuse else r["data"]) for r in body)), None)
                if bad: return out(400, bad)
                pref = req.headers.get("prefer") or ""; keep = "ignore-duplicates" in pref; put = []
                for r in body:
                    if keep and (uid, r["col"], r["id"]) in self.docs: continue
                    put.append({"id": r["id"]})
                    self.docs[(uid, r["col"], r["id"])] = r["data"]; self.stamp[(uid, r["col"], r["id"])] = self._stamp()
                return out(201, put if "return=representation" in pref else None)
            if t == "docs" and m == "PATCH":
                # one row, and only while its updated_at is the one the page read; the answer lists the rows that were changed
                k = (uid, q["col"][0][3:], q["id"][0][3:]); at = q["updated_at"][0][3:]
                if self.fail_post or k[2] in self.fail_patch: return out(500, {"message": "patch boom"})
                if self.bad_400: return out(400, {"code": "PGRST204", "message": "Could not find a column in the schema cache"})
                bad = unstorable("\0" if k[2] in self.refuse else body["data"])
                if bad: return out(400, bad)
                if self.max_row and len(json.dumps(body["data"], ensure_ascii=False).encode()) > self.max_row:
                    return out(400, {"code": "23514", "message": 'new row for relation "docs" violates check constraint "docs_data_size"'})
                if k not in self.docs or self.stamp.get(k, "1970-01-01T00:00:00+00:00") != at: return out(200, [])
                self.docs[k] = body["data"]; self.stamp[k] = self._stamp(); return out(200, [{"id": k[2]}])
            if t == "docs" and m == "DELETE":
                col = q["col"][0][3:]; ids = [re.sub(r"\\(.)", r"\1", x) for x in re.findall(r'"((?:\\.|[^"\\])*)"', q["id"][0])]   # PostgREST escapes " and \ with a backslash
                for i in ids: self.drop(uid, col, i)
                return out(204)
            if t == "feedback" and m == "POST":
                self.feedback.append({"user_id": uid, **body}); return out(201)
            if t == "rpc/delete_my_account" and m == "POST" and self.fail_delete: return out(500, {"message": "delete boom"})
            if t == "rpc/delete_my_account" and m == "POST" and self.files_of(uid): return out(400, {"code": "P0001", "message": "files_left"})
            if t == "rpc/delete_my_account" and m == "POST":
                self.users = {e: x for e, x in self.users.items() if x["id"] != uid}
                self.docs = {k: v for k, v in self.docs.items() if k[0] != uid}
                self.feedback = [f for f in self.feedback if f["user_id"] != uid]
                return out(204)
        return out(404, {"message": "unhandled " + m + " " + u.path})

    def storage(self, route, m, path, out):
        """Supabase Storage with the bucket and the policies of beta/storage.sql, as its source was on 24 Dec 2026 (github.com/supabase/storage): a refusal is HTTP
        400 with the real status inside, a file the policies hide is «not found», and a list of a bucket that does not exist is empty."""
        req = route.request
        no = lambda status, code, error, message: out(400, {"statusCode": str(status), "code": code, "error": error, "message": message})
        uid = self.access.get((req.headers.get("authorization") or "").replace("Bearer ", ""))
        if not uid: return no(403, "InvalidJWT", "Unauthorized", '"exp" claim timestamp check failed')
        mine = lambda name: name.split("/")[0] == uid and "/" in name
        if m == "POST" and path.startswith("list/"):
            b = json.loads(req.post_data_buffer); pre = b["prefix"].rstrip("/") + "/" if b["prefix"] else ""; rows = {}
            for n, f in self.files.items() if self.bucket and path == "list/notebook" else ():
                if not mine(n) or not n.lower().startswith(pre.lower()): continue
                first, _, more = n[len(pre):].partition("/")
                rows[first] = {"name": first, "id": None, "updated_at": None, "created_at": None, "last_accessed_at": None, "metadata": None} if more else \
                    {"name": first, "id": f["id"], "updated_at": f["at"], "created_at": f["at"], "last_accessed_at": f["at"], "metadata": {"size": len(f["body"]), "mimetype": f["type"]}}
            at = b.get("offset", 0); return out(200, [rows[k] for k in sorted(rows)][at:at + min(b.get("limit", 100), 1500)])
        if m == "DELETE" and path == "notebook":
            gone = [n for n in json.loads(req.post_data_buffer)["prefixes"] if mine(n) and n in self.files]
            for n in gone: del self.files[n]
            return out(200, [{"name": n, "bucket_id": "notebook"} for n in gone])
        if m == "GET" and path.startswith("authenticated/"): path = path[len("authenticated/"):]
        bucket, _, name = path.partition("/")
        if not self.bucket or bucket != "notebook": return no(404, "NoSuchBucket", "Bucket not found", "Bucket not found")
        if m == "GET":
            if not mine(name) or name not in self.files or name in self.no_bytes: return no(404, "NoSuchKey", "not_found", "Object not found")
            f = self.files[name]; route.fulfill(status=200, headers={**CORS, "content-type": f["type"], "cache-control": "no-cache"}, body=f["body"]); return
        if m in ("POST", "PUT"):
            body = req.post_data_buffer or b""
            if not re.fullmatch(r"[A-Za-z0-9_/!.*'() &$=@;:+,?-]+", name): return no(400, "InvalidKey", "InvalidKey", "Invalid key: " + name)
            if len(body) > self.max_file: return no(413, "EntityTooLarge", "Payload too large", "The object exceeded the maximum allowed size")
            # replacing needs an update policy, and there is none
            if not mine(name) or m == "PUT" or req.headers.get("x-upsert") == "true": return no(403, "AccessDenied", "Unauthorized", "new row violates row-level security policy")
            if name in self.files: return no(409, "KeyAlreadyExists", "Duplicate", "The resource already exists")
            self.put_file(uid, name[len(uid) + 1:], body, req.headers.get("content-type") or "application/octet-stream")
            return out(200, {"Id": self.files[name]["id"], "Key": "notebook/" + name})
        return out(404, {"message": "unhandled " + m + " " + path})
