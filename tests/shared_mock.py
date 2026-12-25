"""The shared clients' backend for browser tests (41_shared.js): the sign-in of sb_mock.py, and the project_* functions on the real schema (space_db.py)."""
import json
from urllib.parse import urlsplit
from sb_mock import FakeSupabase, CORS
from space_db import SpaceDB
KEY = "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"   # build_pages.sh

class FakeShared(FakeSupabase):
    def __init__(self):
        super().__init__(KEY); self.db = SpaceDB(); self.calls = []
        self.fail = {}   # {function: a status, "lost" = done but the answer never arrives, "drop" = it never arrived}; the last two once
    def add_user(self, email, password):
        uid = self.db.user(email); self.users[email] = {"id": uid, "password": password}; return uid
    def handle(self, route):
        req = route.request; path = urlsplit(req.url).path
        if self.offline or req.method == "OPTIONS" or not path.startswith("/rest/v1/rpc/project_"): return super().handle(route)
        def out(status, body): route.fulfill(status=status, headers={**CORS, "content-type": "application/json"}, body=json.dumps(body))
        if self.hold and self.hold(req.method, path, ""): self.held.append(route); return   # as in sb_mock: no answer until release()
        fn = path.rsplit("/", 1)[1]; bearer = (req.headers.get("authorization") or "").replace("Bearer ", ""); self.calls.append((fn, self.access.get(bearer)))
        if req.headers.get("apikey") != self.key: return out(401, {"message": "No API key"})
        if bearer and bearer not in self.access: return out(401, {"message": "JWT expired"})
        f = self.fail.get(fn)
        if f == "drop": self.fail.pop(fn); return route.abort("connectionreset")
        if isinstance(f, int): return out(f, {"message": "boom"})
        st, body = self.db.ask(op="rpc", uid=self.access.get(bearer), fn=fn, args=json.loads(req.post_data or "{}"))
        if f == "lost": self.fail.pop(fn); return route.abort("connectionreset")
        out(st, body)
