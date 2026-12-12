# 12 Dec 2026: review 1.5. The Gemini key went in the address (?key=…) of the model-list call and of every chat call.
# Addresses are kept where headers are not (proxy logs, extensions, HAR files, "Copy as cURL"), so the key now goes in the
# x-goog-api-key header and never in the address. Both checks FAILED on the build before the fix (js/ai.js).
from harness import *
import json
SEEN = []   # (method, url, x-goog-api-key header)
def gem(route):
    r = route.request; h = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "content-type": "application/json"}
    if r.method == "OPTIONS": return route.fulfill(status=204, headers=h)
    k = r.headers.get("x-goog-api-key"); SEEN.append((r.method, r.url, k))
    if "/models" in r.url and r.method == "GET":
        if k != "invented-key-123": return route.fulfill(status=400, body='{"error":{"message":"API key not valid"}}', headers=h)
        return route.fulfill(status=200, headers=h, body=json.dumps({"models": [{"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]}]}))
    if k != "invented-key-123": return route.fulfill(status=403, body='{"error":{"message":"no key"}}', headers=h)
    route.fulfill(status=200, headers=h, body=json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps({"reply": "تمام يا باشا", "actions": []}, ensure_ascii=False)}]}}]}))
with page(420, 900) as pg:
    pg.context.route("https://generativelanguage.googleapis.com/**", gem)
    pg.click("#ai-fab"); pg.wait_for_timeout(100)
    pg.fill("#ai-key", "wrong-key"); pg.click("#ai-form button[type=submit]"); pg.wait_for_timeout(400)
    ok("رفضت المفتاح" in pg.inner_text("#ai-ov"), "a wrong key is still refused with the same message")
    pg.fill("#ai-key", "invented-key-123"); pg.click("#ai-form button[type=submit]"); pg.wait_for_timeout(500)
    ok((pg.evaluate("aiCfg") or {}).get("model") == "gemini-3.5-flash-lite", "the right key is accepted (sent in the header) and a model is picked")
    if pg.locator("[data-aiq]").count(): pg.click("[data-aiq]"); pg.wait_for_timeout(800)
    ok("تمام يا باشا" in pg.inner_text("#ai-ov"), "a chat request works with the key in the header")
    lst = [s for s in SEEN if s[0] == "GET"]; gen = [s for s in SEEN if s[0] == "POST" and ":generateContent" in s[1]]
    ok(len(lst) >= 2 and len(gen) >= 1, f"setup: saw the model-list calls and a chat call ({len(lst)}, {len(gen)})")
    ok(all(s[2] in ("wrong-key", "invented-key-123") for s in SEEN), "every Gemini request carries the key in x-goog-api-key " + str([s[2] for s in SEEN]))
    bad = [s[1] for s in SEEN if "key=" in s[1] or "invented-key-123" in s[1] or "wrong-key" in s[1]]
    ok(not bad, "the key is in no Gemini address " + str(bad)[:200])

# A network that blocks CORS preflights: a request with a custom header (x-goog-api-key) or a JSON body never starts.
# The app must then fall back to a simple request (no custom header, text/plain), as the old code did, or the assistant cannot work at all there.
# This part FAILED when the fallback also carried the header (it preflighted again and was blocked).
SEEN.clear()
def gem_nopreflight(route):
    r = route.request
    if r.method == "OPTIONS": return route.abort("failed")
    if r.headers.get("x-goog-api-key") or "application/json" in (r.headers.get("content-type") or ""): return route.abort("failed")   # would have needed a preflight
    SEEN.append((r.method, r.url, None)); h = {"access-control-allow-origin": "*", "content-type": "application/json"}
    if "/models" in r.url and r.method == "GET":
        return route.fulfill(status=200, headers=h, body=json.dumps({"models": [{"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]}]}))
    route.fulfill(status=200, headers=h, body=json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps({"reply": "شغال من غير preflight", "actions": []}, ensure_ascii=False)}]}}]}))
with page(420, 900) as pg:
    pg.context.route("https://generativelanguage.googleapis.com/**", gem_nopreflight)
    pg.click("#ai-fab"); pg.wait_for_timeout(100)
    pg.fill("#ai-key", "invented-key-123"); pg.click("#ai-form button[type=submit]"); pg.wait_for_timeout(600)
    ok((pg.evaluate("aiCfg") or {}).get("model") == "gemini-3.5-flash-lite", "preflight blocked: the key is still accepted through the simple-request fallback")
    if pg.locator("[data-aiq]").count(): pg.click("[data-aiq]"); pg.wait_for_timeout(900)
    ok("شغال من غير preflight" in pg.inner_text("#ai-ov"), "preflight blocked: a chat request still works through the fallback")
done()
