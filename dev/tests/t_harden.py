# 30 Nov 2026: hardening found by the two-sided audit (reports/audit-findings-reconciled-2026-11-30.md).
# Each check here FAILED on the build before the fixes (run it on the old build to see), and must pass after.
#  1. section / kind names typed in Settings must never be inserted as HTML (F01)
#  2. a javascript: link in the team sheet field must not become a link (F03)
#  3. deleting a video whose script is not loaded in memory must not lose the script (F06)
from harness import *
import json

XA = '<img src=x onerror="window.__xss=(window.__xss||0)+1">'
XB = '"><svg onload="window.__xss=(window.__xss||0)+1">'

def leaked(pg):
    pg.wait_for_timeout(350)
    return pg.evaluate("()=>({x:window.__xss||0,img:document.querySelectorAll('img[src=\"x\"]').length,svg:document.querySelectorAll('svg[onload]').length,att:[...document.querySelectorAll('[onerror],[onload]')].length})")

# ---------- 1. area and kind names ----------
with page(1366, 860) as pg:
    pg.evaluate("""([a,b])=>{areaCfg={list:[['work',a],['content',b],['study','مذاكرة'],['side','جانبي'],['personal','شخصي']],kinds:{content:[['k1',a],['k2',b]],study:[['k3',b]]}};applyAreaCfg();render()}""", [XA, XB])
    for v in ["today", "all", "area:work", "area:content", "week", "focus", "clients", "notes", "proj", "content", "settings"]:
        pg.evaluate("window.__xss=0"); pg.evaluate(f"goView('{v}')"); r = leaked(pg)
        ok(r["x"] == 0 and r["img"] == 0 and r["svg"] == 0 and r["att"] == 0, f"names with HTML are shown as text in: {v} {r if r['x'] or r['img'] or r['svg'] or r['att'] else ''}")
    pg.evaluate("goView('all')"); pg.evaluate("openEditor(null)"); pg.wait_for_timeout(150)
    pg.select_option("#f-area", "content"); pg.dispatch_event("#f-area", "change"); r = leaked(pg)
    ok(r["x"] == 0 and r["img"] == 0 and r["svg"] == 0 and r["att"] == 0, f"task editor: area and kind lists are plain text {r if r['x'] or r['img'] or r['svg'] or r['att'] else ''}")
    ok(XA in pg.eval_on_selector_all("#f-area option", "e=>e.map(o=>o.textContent)") or XB in pg.eval_on_selector_all("#f-area option", "e=>e.map(o=>o.textContent)"), "the typed text itself is still what the user sees (not stripped)")
    pg.click("#ed-cancel")

# ---------- 2. team sheet link ----------
with page(1366, 860) as pg:
    pg.evaluate("team=[{id:'p1',name:'أحمد',sheet:'javascript:window.__xss=1'},{id:'p2',name:'كريم',sheet:'https://docs.google.com/spreadsheets/d/x'},{id:'p3',name:'سامر',sheet:'  JaVaScRiPt:alert(1)'}];goView('team')")
    pg.wait_for_timeout(250)
    hrefs = pg.eval_on_selector_all("#view a[href]", "e=>e.map(a=>a.getAttribute('href'))")
    ok(not any(h.strip().lower().startswith("javascript:") for h in hrefs), "team sheet: no javascript: link " + str(hrefs))
    ok(any(h.startswith("https://docs.google.com/") for h in hrefs), "team sheet: a normal https link still works")

# ---------- 3. deleting a video whose script is not in memory ----------
VID = {"v1": {"title": "فيديو للاختبار", "status": "idea", "order": 100, "f": {}, "createdAt": 1700000001000, "updatedAt": 1700000001000}}
SCR = {"v1": {"blocks": [{"id": "b1", "t": "p", "x": "سكريبت مهم لازم ميضيعش"}], "at": 1700000001000}}
with page(1440, 900) as pg:
    pg.gh.put_text("data/videos.json", json.dumps(VID, ensure_ascii=False, indent=1) + "\n", "seed")
    pg.gh.put_text("data/videoscripts.json", json.dumps(SCR, ensure_ascii=False, indent=1) + "\n", "seed")
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(900)
    pg.evaluate("goView('content')"); pg.wait_for_timeout(300)
    pg.evaluate("ctEnsureScripts()"); pg.wait_for_timeout(700)
    # the state that happens right after creating another video: scripts «loaded» but this one is not in memory
    pg.evaluate("vscripts={};vscriptsLoaded=true")
    pg.evaluate("ctDeleteVideo('v1')"); pg.wait_for_timeout(1500)
    tr = [d for d in pg.gh.load_json("trash").values() if d.get("kind") == "video" and d.get("id") == "v1"]
    sc = pg.gh.load_json("videoscripts").get("v1")
    kept_in_trash = bool(tr) and "ميضيعش" in json.dumps((tr[0].get("data") or {}).get("_script"), ensure_ascii=False)
    refused = "v1" in pg.gh.load_json("videos") and sc is not None
    ok(kept_in_trash or refused, f"video delete with an unloaded script: script kept in trash (or delete refused). trash={bool(tr)} script_doc={sc is not None}")
done()
