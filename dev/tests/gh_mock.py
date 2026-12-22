# In-memory fake of the parts of the GitHub REST API the notebook uses, served through Playwright routing.
# It answers like the real API where the app has special handling:
#   - a PUT with no sha on a file that exists is 422, a stale sha is 409 (real GitHub does the same)
#   - an unknown branch (?ref= on GET, "branch" in a PUT body) is 404; GET /branches lists self.branches ([] = empty new repo)
#   - a file over 1 MB comes back with content "" and encoding "none"; the text is then served by /git/blobs/<sha>
#   - repo names ignore case
#   - fail(...) forces the next matching call(s) to a status (403, 404, 422, 429, 5xx ...), with headers, or to hang
import json, base64, hashlib, re, itertools
from urllib.parse import urlparse, parse_qs

class FakeGitHub:
    def __init__(self, repo="MalekAhmed01/daftar-malek-data", token="good-token"):
        self.repo, self.token = repo, token
        self.other_repos = []  # more repo names the token can see (connect screen only)
        self.branches = ["main", "test"]   # the trial build reads and writes "test", the live build "main"; files are one flat map
        self.files = {}        # path -> text
        self.shas = {}         # path -> sha
        self.commits = []      # (path, message)
        self.offline = False
        self.calls = []        # (method, path) of every call, answered or not
        self.log = []          # (method, path, status) of every answered call
        self.rules = []        # forced answers, see fail()
        self._n = itertools.count(1)

    def fail(self, status=500, method=None, path=None, times=1, headers=None, body=None, hang=False):
        """Force matching calls to fail. method: "GET"/"PUT"/None = any. path: regex searched in the URL path, None = any.
        times: how many calls (None = until self.rules.clear()). hang=True: never answer (for timeout tests)."""
        self.rules.append({"status": status, "method": method, "path": path, "times": times, "headers": headers or {}, "body": body, "hang": hang})

    def count(self, method, path):
        return len([1 for m, p in self.calls if m == method and re.search(path, p)])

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
        hdr = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*", "access-control-expose-headers": "*", "content-type": "application/json"}
        def send(status, body, extra=None):
            self.log.append((req.method, u.path, status))
            return route.fulfill(status=status, headers={**hdr, **(extra or {})}, body=body)
        nf = lambda: send(404, '{"message":"Not Found"}')
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=hdr)
        for rule in self.rules:
            if (rule["method"] in (None, req.method)) and (rule["path"] is None or re.search(rule["path"], u.path)):
                if rule["times"] is not None:
                    rule["times"] -= 1
                    if rule["times"] <= 0: self.rules.remove(rule)
                if rule["hang"]: return          # never answered: the request stays open until the page gives up
                return send(rule["status"], rule["body"] or '{"message":"forced by the test"}', rule["headers"])
        if req.headers.get("authorization") != "Bearer " + self.token:
            return send(401, '{"message":"Bad credentials"}')
        lp = u.path.lower()
        if any(lp == f"/repos/{r}".lower() for r in self.other_repos):
            return send(200, json.dumps({"full_name": u.path[7:], "permissions": {"push": True}}))
        base = f"/repos/{self.repo}"
        if not lp.startswith(base.lower()):
            return nf()
        rest = u.path[len(base):]
        if rest == "":
            return send(200, json.dumps({"full_name": self.repo, "permissions": {"push": True}}))
        if rest == "/branches" and req.method == "GET":
            return send(200, json.dumps([{"name": b} for b in self.branches]))
        m = re.match(r"/git/blobs/(\w+)$", rest)
        if m and req.method == "GET":
            for p, s in self.shas.items():
                if s == m.group(1):
                    return send(200, json.dumps({"content": base64.b64encode(self.files[p].encode()).decode(), "encoding": "base64", "sha": s}))
            return nf()
        body = json.loads(req.post_data or "{}") if req.method in ("PUT", "DELETE") else {}
        ref = body.get("branch") or (parse_qs(u.query).get("ref") or ["main"])[0]
        known = ref in self.branches
        if rest == "/contents/data" and req.method == "GET":
            if not known: return nf()
            lst = [{"name": p.split("/")[-1], "path": p, "sha": s} for p, s in self.shas.items() if p.startswith("data/")]
            return send(200, json.dumps(lst))
        m = re.match(r"/contents/(.+)$", rest)
        if m and not known and not (req.method == "PUT" and not self.branches):
            return nf()                          # unknown branch; the first PUT into an empty repo creates the branch
        if m and m.group(1).startswith("files/"):
            path = m.group(1); self.__dict__.setdefault("blobs", {}); self.__dict__.setdefault("bshas", {})
            if req.method == "GET":
                if path not in self.blobs: return nf()
                return send(200, json.dumps({"content": self.blobs[path], "encoding": "base64", "sha": self.bshas[path]}))
            if req.method == "PUT":
                cur = self.bshas.get(path)
                if cur and body.get("sha") != cur: return send(409, '{"message":"sha mismatch"}')
                self.blobs[path] = body["content"]; self.bshas[path] = hashlib.sha1((body["content"] + str(next(self._n))).encode()).hexdigest(); self.commits.append((path, body["message"]))
                return send(201, json.dumps({"content": {"sha": self.bshas[path]}}))
            if req.method == "DELETE":
                if body.get("sha") != self.bshas.get(path): return send(409, '{"message":"sha mismatch"}')
                self.blobs.pop(path, None); self.bshas.pop(path, None); self.commits.append((path, body["message"]))
                return send(200, '{}')
        if m:
            path = m.group(1)
            if req.method == "GET":
                if path not in self.files:
                    return nf()
                txt = self.files[path]; size = len(txt.encode())
                if size > 1000000:
                    return send(200, json.dumps({"content": "", "encoding": "none", "sha": self.shas[path], "size": size}))
                b = base64.b64encode(txt.encode()).decode()
                return send(200, json.dumps({"content": b, "encoding": "base64", "sha": self.shas[path], "size": size}))
            if req.method == "PUT":
                cur = self.shas.get(path)
                if cur and not body.get("sha"):
                    return send(422, '{"message":"Invalid request.\\n\\n\\"sha\\" wasn\'t supplied."}')
                if cur and body.get("sha") != cur:
                    return send(409, json.dumps({"message": path + " does not match " + str(body.get("sha"))}))
                if not cur and body.get("sha"):
                    return send(422, '{"message":"sha given for new file"}')
                if not self.branches: self.branches.append(ref)
                self.put_text(path, base64.b64decode(body["content"]).decode(), body["message"])
                return send(201 if not cur else 200, json.dumps({"content": {"sha": self.shas[path]}}))
        return nf()
