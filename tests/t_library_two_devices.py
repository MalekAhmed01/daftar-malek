# #14: a library file edited on another device is never written over by an older copy kept in this page.
import base64, json
from harness import *
P = "files/f1/a.md"
b = lambda t: base64.b64encode(t.encode()).decode()
def other(pg, text, index=True):   # another device saves the file, and its line in the list
    pg.gh.blobs[P] = b(text); pg.gh.bshas[P] = "sha-" + text
    if index: pg.gh.put_text("data/files.json", json.dumps({"f1": {"name": "a.md", "type": "md", "size": 3, "path": P, "sha": "sha-" + text, "at": 1}}))
def start(pg):
    pg.gh.blobs = {}; pg.gh.bshas = {}; other(pg, "one"); pg.reload(); pg.wait_for_timeout(500); pg.tab("files"); open_(pg)
def open_(pg): pg.click('[data-fopen="f1"]'); until(pg, "fOpen&&!fOpen.loading")
def edit(pg, text): pg.click("[data-fedit]"); pg.fill("#fv-text", text); pg.click("[data-fsave]"); until(pg, "!fSaving"); pg.wait_for_timeout(200)
def now(pg): return base64.b64decode(pg.gh.blobs[P]).decode()
with page(1280, 900) as pg:
    start(pg); ok(pg.evaluate("fOpen.text") == "one", "opens")
    pg.click("[data-fback]"); other(pg, "two"); pg.evaluate("db.load('files')"); until(pg, "lib[0].sha==='sha-two'")
    open_(pg); ok(pg.evaluate("fOpen.text") == "two", "opened again: the other device's text, not the one kept from before: " + str(pg.evaluate("fOpen.text")))
    edit(pg, "two+"); ok(now(pg) == "two+", "and it can be edited: " + now(pg))
    pg.click("[data-fback]") if pg.locator("[data-fback]").count() else None
with page(1280, 900) as pg:
    start(pg); other(pg, "two", index=False); edit(pg, "mine")
    ok(now(pg) == "two", "changed there while open here: not written over")
    ok("جهاز آخر" in pg.inner_text("#toast"), "and it says why: " + pg.inner_text("#toast"))
    ok(pg.evaluate("$('#fv-text').value") == "mine", "what was typed stays on the screen to copy")
    pg.evaluate("fClose();render()"); open_(pg)
    ok(pg.evaluate("fOpen.text") == "two", "opened again: the saved text, not the one that was refused: " + str(pg.evaluate("fOpen.text")))
    edit(pg, "two+mine"); ok(now(pg) == "two+mine", "and the next save goes through: " + now(pg))
done()
