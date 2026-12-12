# In-memory fake of the parts of the GitHub REST API the notebook uses, served through Playwright routing.
import json, base64, hashlib, re, itertools
from urllib.parse import urlparse

class FakeGitHub:
    def __init__(self, repo="MalekAhmed01/daftar-malek-data", token="good-token"):
        self.repo, self.token = repo, token
        self.files = {}        # path -> text
        self.shas = {}         # path -> sha
        self.commits = []      # (path, message)
        self.offline = False
        self.calls = []
        self._n = itertools.count(1)

    def put_text(self, path, text, message="external"):
        self.files[path] = text
        self.shas[path] = hashlib.sha1((text + str(next(self._n))).encode()).hexdigest()
        self.commits.append((path, message))

    def load_json(self, name):
        t = self.files.get(f"data/{name}.json")
        return json.loads(t) if t else {}

    def seed(self, data):
        for c, docs in data.items():
            self.put_text(f"data/{c}.json", json.dumps(docs, ensure_ascii=False, indent=1) + "\n", "seed")
        self.commits.clear()

    def handle(self, route):
        req = route.request
        u = urlparse(req.url)
        self.calls.append((req.method, u.path))
        if self.offline:
            return route.abort("internetdisconnected")
        hdr = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*", "content-type": "application/json"}
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=hdr)
        if req.headers.get("authorization") != "Bearer " + self.token:
            return route.fulfill(status=401, headers=hdr, body='{"message":"Bad credentials"}')
        base = f"/repos/{self.repo}"
        if not u.path.startswith(base):
            return route.fulfill(status=404, headers=hdr, body='{"message":"Not Found"}')
        rest = u.path[len(base):]
        if rest == "":
            return route.fulfill(status=200, headers=hdr, body=json.dumps({"full_name": self.repo, "permissions": {"push": True}}))
        if rest == "/contents/data" and req.method == "GET":
            lst = [{"name": p.split("/")[-1], "path": p, "sha": s} for p, s in self.shas.items() if p.startswith("data/")]
            return route.fulfill(status=200, headers=hdr, body=json.dumps(lst))
        m = re.match(r"/contents/(.+)$", rest)
        if m and m.group(1).startswith("files/"):
            path = m.group(1); self.__dict__.setdefault("blobs", {}); self.__dict__.setdefault("bshas", {})
            if req.method == "GET":
                if path not in self.blobs: return route.fulfill(status=404, headers=hdr, body='{"message":"Not Found"}')
                return route.fulfill(status=200, headers=hdr, body=json.dumps({"content": self.blobs[path], "encoding": "base64", "sha": self.bshas[path]}))
            body = json.loads(req.post_data or "{}")
            if req.method == "PUT":
                cur = self.bshas.get(path)
                if cur and body.get("sha") != cur: return route.fulfill(status=409, headers=hdr, body='{"message":"sha mismatch"}')
                self.blobs[path] = body["content"]; self.bshas[path] = hashlib.sha1((body["content"] + str(next(self._n))).encode()).hexdigest(); self.commits.append((path, body["message"]))
                return route.fulfill(status=201, headers=hdr, body=json.dumps({"content": {"sha": self.bshas[path]}}))
            if req.method == "DELETE":
                if body.get("sha") != self.bshas.get(path): return route.fulfill(status=409, headers=hdr, body='{"message":"sha mismatch"}')
                self.blobs.pop(path, None); self.bshas.pop(path, None); self.commits.append((path, body["message"]))
                return route.fulfill(status=200, headers=hdr, body='{}')
        if m:
            path = m.group(1)
            if req.method == "GET":
                if path not in self.files:
                    return route.fulfill(status=404, headers=hdr, body='{"message":"Not Found"}')
                b = base64.b64encode(self.files[path].encode()).decode()
                return route.fulfill(status=200, headers=hdr, body=json.dumps({"content": b, "encoding": "base64", "sha": self.shas[path], "size": len(self.files[path])}))
            if req.method == "PUT":
                body = json.loads(req.post_data)
                cur = self.shas.get(path)
                if cur and body.get("sha") != cur:
                    return route.fulfill(status=409, headers=hdr, body='{"message":"sha mismatch"}')
                if not cur and body.get("sha"):
                    return route.fulfill(status=422, headers=hdr, body='{"message":"sha given for new file"}')
                self.put_text(path, base64.b64decode(body["content"]).decode(), body["message"])
                return route.fulfill(status=201 if not cur else 200, headers=hdr, body=json.dumps({"content": {"sha": self.shas[path]}}))
        return route.fulfill(status=404, headers=hdr, body='{"message":"Not Found"}')
