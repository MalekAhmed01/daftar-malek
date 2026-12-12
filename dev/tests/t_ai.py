from harness import *
import json
CALLS=[]; MODE={"limit_first":False}
def gem(route):
    r=route.request; h={"access-control-allow-origin":"*","content-type":"application/json"}
    u=r.url
    if "/models?" in u and r.method=="GET":
        if r.headers.get("x-goog-api-key")=="bad": return route.fulfill(status=400,body='{"error":{}}',headers=h)
        return route.fulfill(status=200,headers=h,body=json.dumps({"models":[{"name":"models/gemini-3.8-flash","supportedGenerationMethods":["generateContent"]},{"name":"models/gemini-3.5-flash-lite","supportedGenerationMethods":["generateContent"]},{"name":"models/gemini-embedding-2","supportedGenerationMethods":["embedContent"]}]}))
    if MODE.get("nojson") and "application/json" in (r.headers.get("content-type") or ""): return route.abort("failed")
    body=json.loads(r.post_data); CALLS.append((u.split("/models/")[1].split(":")[0],body))
    if MODE["limit_first"] and len(CALLS)==1: return route.fulfill(status=429,body='{}',headers=h)
    sysmsg=body["systemInstruction"]["parts"][0]["text"]
    import re
    tid=re.search(r"\n(d1018-3) \|",sysmsg)
    out={"reply":"رتبتلك اليوم: ابدأ بفيديو الواحة.","actions":[{"type":"pri","id":"d1018-3","pri":"red"},{"type":"sub","parent":"d1018-3","title":"قص اللقطات"},{"type":"add","title":"كلم النخلة","area":"work","today":True},{"type":"note","text":"نام بدري"},{"type":"plan","id":"مش-موجود"}]}
    route.fulfill(status=200,headers=h,body=json.dumps({"candidates":[{"content":{"parts":[{"text":"```json\n"+json.dumps(out,ensure_ascii=False)+"\n```"}]}}]}))
with page(420,900) as pg:
    pg.context.route("https://generativelanguage.googleapis.com/**",gem)
    ok(pg.is_visible("#ai-fab"),"✦ button visible")
    pg.click("#ai-fab"); pg.wait_for_timeout(100)
    ok(pg.is_visible("#ai-key") and "Gemini" in pg.inner_text("#ai-ov"),"first open asks for a free key (Gemini default)")
    pg.fill("#ai-key","bad"); pg.click("#ai-form button[type=submit]"); pg.wait_for_timeout(300)
    ok("رفضت المفتاح" in pg.inner_text("#ai-ov"),"bad key message")
    pg.fill("#ai-key","good"); pg.click("#ai-form button[type=submit]"); pg.wait_for_timeout(400)
    cfg=pg.evaluate("aiCfg"); ok(cfg["model"]=="gemini-3.5-flash-lite" and "embedding" not in " ".join(cfg["models"]),"picks Flash-Lite, skips non-chat models")
    ok("test:ai-cfg" in pg.evaluate("Object.keys(localStorage)") and "ai" not in json.dumps(pg.gh.load_json("settings")),"key kept in browser only, not in the repo")
    CALLS.clear(); MODE["limit_first"]=True
    pg.click('[data-aiq]'); pg.wait_for_timeout(600)
    ok(len(CALLS)==2 and CALLS[0][0]!=CALLS[1][0],"daily limit on one model → tries another by itself")
    ok("d1018-3" in CALLS[1][1]["systemInstruction"]["parts"][0]["text"],"sends the open tasks as context")
    v=pg.inner_text("#ai-ov"); ok("رتبتلك اليوم" in v and pg.locator("[data-aiact]").count()==4,"reply + 4 valid proposals (bad id dropped)")
    pg.screenshot(path=S+"/ai.png")
    pg.locator("[data-aiact]").nth(3).uncheck()
    n0=len(pg.evaluate("tasks"))
    pg.click("[data-aiapply]"); pg.wait_for_timeout(1600)
    t=pg.gh.load_json("tasks")
    ok(t["d1018-3"]["pri"]=="red","applied: color")
    ok(any(x.get("parentId")=="d1018-3" and x["title"]=="قص اللقطات" and x["client"]==t["d1018-3"]["client"] for x in t.values()),"applied: subtask takes parent's client")
    ok(any(x["title"]=="كلم النخلة" and x["client"]=="النخلة" and x["planDate"]==pg.evaluate("today()") for x in t.values()),"applied: new task for today with client")
    ok(not any(n["text"]=="نام بدري" for n in pg.gh.load_json("notes").values()),"unticked proposal not applied")
    MODE["nojson"]=True
    pg.fill("#ai-text","شكراً"); pg.press("#ai-text","Enter"); pg.wait_for_timeout(700); ok(len(CALLS)==3 and "رتبتلك" in pg.inner_text("#ai-msgs").split("شكراً")[-1],"Enter sends; JSON blocked → retries as plain text and works")
    MODE["nojson"]=False
    pg.keyboard.press("Escape"); ok(pg.is_hidden("#ai-ov"),"Esc closes")
    pg.tab("all"); pg.click('[data-edit="d1018-4"]'); (None if pg.is_visible("#ed-more") else pg.click("#ed-more-b")); ok(pg.is_visible("#ed-ai"),"editor has ✦ قسّمه"); pg.click("#ed-ai"); pg.wait_for_timeout(500)
    ok("قسّم التاسك" in CALLS[-1][1]["contents"][-1]["parts"][0]["text"] and "d1018-4" in CALLS[-1][1]["contents"][-1]["parts"][0]["text"],"قسّمه sends the task")
done()
