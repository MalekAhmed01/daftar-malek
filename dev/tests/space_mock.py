"""The shared space's backend for browser tests: the sign-in of sb_mock.py, and the space_* functions on the real schema (space_db.py)."""
import json
from urllib.parse import urlsplit
from sb_mock import FakeSupabase, CORS
from space_db import SpaceDB
SITE = "https://space.example.test/"
URL, KEY = "https://example-project.supabase.co", "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"   # build_space.py's placeholders

class FakeSpace(FakeSupabase):
    def __init__(self, key=KEY):
        super().__init__(key); self.db = SpaceDB(); self.calls = []; self.fail = {}   # fail: {function: status, or "lost" = done, but the answer never arrives}
    def add_user(self, email, password):
        uid = super().add_user(email, password); self.db.user(email, uid); return uid
    def handle(self, route):
        req = route.request; path = urlsplit(req.url).path
        if self.offline or req.method == "OPTIONS" or not path.startswith("/rest/v1/rpc/space_"): return super().handle(route)
        def out(status, body): route.fulfill(status=status, headers={**CORS, "content-type": "application/json"}, body=json.dumps(body))
        fn = path.rsplit("/", 1)[1]; self.calls.append(fn); bearer = (req.headers.get("authorization") or "").replace("Bearer ", "")
        if req.headers.get("apikey") != self.key: return out(401, {"message": "No API key"})
        if bearer and bearer not in self.access: return out(401, {"message": "JWT expired"})
        f = self.fail.get(fn)
        if isinstance(f, int): return out(f, {"message": "boom"})
        st, body = self.db.ask(op="rpc", uid=self.access.get(bearer), fn=fn, args=json.loads(req.post_data or "{}"))
        if f == "lost": self.fail.pop(fn); return route.abort("connectionreset")
        out(st, body)
