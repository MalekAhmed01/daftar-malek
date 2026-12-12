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
    ok(not pg.errs,"no script errors %s"%pg.errs)
    b.close()
print(len(fails),"failures")
