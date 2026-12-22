import re
# 9 Dec: the assistant request in the beta carries the signed-in account's token, and the script's auth/limit errors show friendly messages.
import os, json
from playwright.sync_api import sync_playwright
exec(open("t_beta.py",encoding="utf8").read().split("with sync_playwright() as p:")[0])
# The shared-assistant URL is baked in at build time from dev/appscript/demo_url.txt, a private file that is not in the repo,
# so a fresh build has DEMO_AI_URL="" and no assistant. Put a fake script URL in the served page, exactly where the build would.
_E=re.compile(r'const DEMO_AI_URL="[^"]*";'); assert len(_E.findall(HTML))==1, "build changed: DEMO_AI_URL line not found"
HTML=_E.sub('const DEMO_AI_URL="https://script.google.com/macros/s/TEST/exec";',HTML)   # also replaces a real URL baked in on the owner's machine
bodies=[]; mode={"v":"ok"}
sb.docs[(A,"config","app")]={"name":"دفتر تجربة","welcomed":True,"introDone":True}   # no welcome and no tour over the page: the test clicks the assistant button
def script(r):
    bodies.append(json.loads(r.request.post_data or "{}"))
    out={"ok":True,"text":json.dumps({"reply":"أهلاً","actions":[]})} if mode["v"]=="ok" else {"ok":False,"err":mode["v"]}
    r.fulfill(status=200,content_type="application/json",headers={"access-control-allow-origin":"*"},body=json.dumps(out))
with sync_playwright() as p:
    b, ctx, pg = ctx_for(p)
    ctx.unroute("https://script.google.com/**"); ctx.route("https://script.google.com/**",script)
    pg.goto(SITE); pg.wait_for_timeout(800)
    login(pg,"sara@example.com","pass-a-123"); pg.wait_for_timeout(800)
    # skip welcome/tour if present
    for _ in range(6):
        for sel in ["#wl-skip","[data-wl-skip]","#tour-skip",".wl-skip"]:
            if pg.locator(sel).count() and pg.locator(sel).first.is_visible(): pg.locator(sel).first.click(); pg.wait_for_timeout(200)
    r=pg.evaluate("""async()=>{aiMsgs=[];try{const x=await aiCall("اهلا");return {ok:1,reply:x.reply}}catch(e){return {err:e.message}}}""")
    ok(r.get("reply")=="أهلاً","assistant answers: %s"%r)
    tok=bodies[-1].get("token","") if bodies else ""
    ok(len(tok)>20,"request carries the account token (len %d)"%len(tok))
    ok(tok==pg.evaluate("sbSess.access_token"),"token is the session's access token")
    for m,txt in [("auth","سجّل الدخول"),("user_limit","الحد اليومي")]:
        mode["v"]=m
        e=pg.evaluate("""async()=>{try{await aiCall("x");return ""}catch(e){return e.message}}""")
        ok(e==m,"script error %s reaches the app as %s"%(m,e))
    # 12 Dec (review 6.5): the friendly text itself, through the panel the user types in. The account has two spare models, as a real
    # key would, so a retry on another model would show as a second request: auth and the daily limit must not retry.
    pg.evaluate("aiMsgs=[];aiCfg.models=['gemini-x-flash','gemini-x-flash-lite']")
    if pg.locator("#bt-new-ok").count(): pg.click("#bt-new-ok"); pg.wait_for_timeout(200)   # the «اللي جد» card
    pg.click("#ai-fab"); pg.wait_for_timeout(200)
    for m,txt in [("auth","سجّل الدخول تاني عشان المساعد يشتغل."),("user_limit","وصلت للحد اليومي للمساعد. كمّل بكره.")]:
        mode["v"]=m; n0=len(bodies)
        pg.fill("#ai-text","سؤال "+m); pg.press("#ai-text","Enter"); pg.wait_for_timeout(900)
        last=pg.locator("#ai-msgs .ai-m.bot").last.inner_text() if pg.locator("#ai-msgs .ai-m.bot").count() else ""
        ok(last.strip()==txt,"script error %s: the panel shows the friendly message: %s"%(m,last[:80]))
        ok(len(bodies)-n0==1,"script error %s: one request, no retry on another model (%d)"%(m,len(bodies)-n0))
    mode["v"]="limit"; n0=len(bodies)
    pg.fill("#ai-text","سؤال limit"); pg.press("#ai-text","Enter"); pg.wait_for_timeout(1200)
    ok(len(bodies)-n0==3 and "خلصت الحدود" in pg.locator("#ai-msgs .ai-m.bot").last.inner_text(),"the shared quota error still tries the other models, then says so (%d requests)"%(len(bodies)-n0))
    ok(not pg.errs,"no script errors %s"%pg.errs)
    b.close()
print(len(fails),"failures")
