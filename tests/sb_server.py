# Runs scripts/sb_backup.py as a real program against the fake Supabase (sb_mock.py) behind a small local HTTP server.
# For t_sb_backup, t_sb_import and t_sb_files. All data in them is invented.
import json, os, shutil, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, parse_qs, urlencode
from sb_mock import FakeSupabase

S = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(S, "..", "scripts", "sb_backup.py")
KEY = "sb_publishable_EXAMPLE"
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + str(m)); c or fails.append(m)

sb = FakeSupabase(KEY)
# what the server does wrong in one test: cap = most rows per answer, list = most files per answer, fail = f(method, url) -> "500" | "cut", after = f(method, url)
net = {"cap": None, "list": None, "fail": None, "after": None}
seen = []   # (method, path, authorization) of every request that reached the server

class Req:
    def __init__(self, method, url, headers, data): self.method, self.url, self.headers, self.post_data, self.post_data_buffer, self.failure = method, url, headers, data, data, None
class Route:
    def __init__(self, req): self.request, self.answer = req, None
    def fulfill(self, status=200, headers=None, body="", **_): self.answer = (status, headers or {}, body)
    def abort(self, *_): self.answer = None

class Server(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def go(self):
        n = int(self.headers.get("content-length") or 0)
        data = self.rfile.read(n) if n else None
        path = self.path
        u = urlsplit(path); q = parse_qs(u.query)
        if net["cap"] and "limit" in q:
            q["limit"] = [str(min(int(q["limit"][0]), net["cap"]))]; path = u.path + "?" + urlencode(q, doseq=True)
        if net["list"] and "/object/list/" in path: b = json.loads(data); data = json.dumps({**b, "limit": min(b["limit"], net["list"])}).encode()
        seen.append((self.command, self.path, self.headers.get("authorization")))
        how = net["fail"] and net["fail"](self.command, self.path)
        if how == "302":
            self.send_response(302); self.send_header("location", "/elsewhere"); self.send_header("content-length", "0"); self.end_headers(); return
        if how == "lost":   # says the write was done and does nothing
            self.send_response(201); self.send_header("content-length", "0"); self.end_headers(); return
        if how == "500":
            self.send_response(500); self.send_header("content-length", "46"); self.end_headers()
            self.wfile.write(b'{"message":"SECRET-ROW-CONTENT failing row!!"}'); return
        r = Route(Req(self.command, "http://x" + path, {k.lower(): v for k, v in self.headers.items()}, data))
        sb.handle(r)
        status, headers, body = r.answer
        raw = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        for k, v in headers.items():
            if k.lower() != "content-length": self.send_header(k, v)
        self.send_header("content-length", str(len(raw) + (100 if how == "cut" else 0)))
        self.end_headers(); self.wfile.write(raw[: len(raw) // 2] if how == "cut" else raw)
        if how == "cut": self.close_connection = True
        if net["after"]: net["after"](self.command, self.path)
    do_GET = do_POST = do_PATCH = do_DELETE = go

class Quiet(HTTPServer):
    def handle_error(self, *_): pass     # a program stopped in the middle hangs up on us
httpd = Quiet(("127.0.0.1", 0), Server)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d" % httpd.server_address[1]

def run(*args, email="owner@example.com", pw="pass-a-123", url=URL):
    env = {**os.environ, "DAFTAR_SB_URL": url, "DAFTAR_SB_KEY": KEY, "DAFTAR_SB_EMAIL": email, "DAFTAR_SB_PASSWORD": pw, "NO_PROXY": "127.0.0.1"}
    r = subprocess.run([sys.executable, SCRIPT, *args], env=env, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr

def tree(d):
    out = {}
    for base, _, files in os.walk(d):
        for f in files:
            p = os.path.join(base, f); out[os.path.relpath(p, d)] = open(p, "rb").read()
    return out
def load(d, col): return json.load(open(os.path.join(d, "data", col + ".json"), encoding="utf8"))
