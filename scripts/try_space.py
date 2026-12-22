"""Try the shared space on this computer, with two invented accounts, before it has an address or a live database.
  python3 scripts/try_space.py            then open the address it prints; stop it with Ctrl+C
The page and the database rules are the real ones (tests/space_mock.py); everything is in memory and is gone when it stops.
Needs node and tests/npmm (docs/development.md, Tests). It listens on this computer only.
"""
import datetime, http.server, os, subprocess, sys, tempfile, types
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, "../tests"))
import testclock
testclock.noon = lambda: datetime.datetime.now(testclock.ZONE)   # the tests run at a fixed noon; here sessions follow the real clock
from space_mock import FakeSpace, KEY
PORT = int(os.environ.get("PORT", "8123")); URL = f"http://localhost:{PORT}"
ACCOUNTS = [("nour@example.invalid", "try-space-1"), ("tarek@example.invalid", "try-space-2")]

with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable, os.path.join(here, "build_space.py"), d + "/p.html"], check=True, env={**os.environ, "DAFTAR_SB_URL": URL, "DAFTAR_SB_KEY": KEY})
    PAGE = open(d + "/p.html", "rb").read()
sb = FakeSpace()
for mail, pw in ACCOUNTS: sb.add_user(mail, pw)

class Handler(http.server.BaseHTTPRequestHandler):
    def answer(self, status=200, headers=None, body=b""):
        body = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.send_header("content-length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do(self):
        if self.command == "GET" and self.path == "/": return self.answer(headers={"content-type": "text/html; charset=utf-8", "cache-control": "no-store"}, body=PAGE)
        if not self.path.startswith(("/rest/v1/", "/auth/v1/")): return self.answer(404)
        data = self.rfile.read(int(self.headers.get("content-length") or 0)).decode()
        # the fake backend speaks to Playwright's route object; this one has the same three parts
        sb.handle(types.SimpleNamespace(request=types.SimpleNamespace(url=URL + self.path, method=self.command, headers={k.lower(): v for k, v in self.headers.items()}, post_data=data),
                                        fulfill=self.answer, abort=lambda *_: self.answer(503)))
    do_GET = do_POST = do_PUT = do_OPTIONS = do
    def log_message(self, *_): pass

print(f"\n  افتح:  {URL}\n\n  الحساب الأول:  {ACCOUNTS[0][0]}   {ACCOUNTS[0][1]}\n  الحساب التاني: {ACCOUNTS[1][0]}  {ACCOUNTS[1][1]}   (في شباك خاص، بلينك الدعوة)\n\n  كله في الذاكرة وبيتمسح لما تقفل بـ Ctrl+C\n", flush=True)
try: http.server.HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
except KeyboardInterrupt: sb.db.close()
