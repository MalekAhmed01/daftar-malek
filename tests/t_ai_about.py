"""«عرّف المساعد بنفسك»: what the owner writes in Settings is saved in the notebook (config/assistant) and sent with each question."""
from harness import *
import json
ABOUT="أنا مصمم جرافيك </textarea><img src=x onerror=window.pwned=1> وأصحى الظهر"
CALLS=[]
def gem(route):
    h={"access-control-allow-origin":"*","content-type":"application/json"}
    if route.request.method!="POST": return route.fulfill(status=200,headers=h,body="{}")
    CALLS.append(json.loads(route.request.post_data)["systemInstruction"]["parts"][0]["text"])
    route.fulfill(status=200,headers=h,body=json.dumps({"candidates":[{"content":{"parts":[{"text":'{"reply":"ok","actions":[]}'}]}}]}))
def ask(pg):
    n=len(CALLS); pg.evaluate("aiCfg={prov:'gemini',key:'k',model:'gemini-3.5-flash-lite',models:[]};aiSend('hi')"); pg.wait_for_timeout(600)
    return CALLS[-1] if len(CALLS)>n else ""
def stored(pg): return (pg.gh.load_json("config").get("assistant") or {}).get("about")
for build in [None,SB_BUILD]:
    print("== "+(build or "stage"))
    with page(400,900,**({"build":build} if build else {})) as pg:
        pg.context.route("https://generativelanguage.googleapis.com/**",gem)
        first=ask(pg); ok(first and "بكلامه" not in first,"nothing written: the question carries no description")
        pg.tab("settings"); ok(pg.locator("#ai-about").count()==1,"settings has the box")
        ok(pg.get_by_label("عرّف المساعد بنفسك").count()>=1,"the box is named")
        pg.fill("#ai-about","  "+ABOUT+"  "); pg.evaluate("render()")
        ok(ABOUT in pg.input_value("#ai-about"),"a redraw while typing keeps the text")
        pg.press("#ai-about","Tab"); pg.wait_for_timeout(1600)
        ok(stored(pg)==ABOUT,"saved in the notebook, trimmed: "+repr(stored(pg)))
        pg.tab("today"); pg.tab("settings")
        ok(pg.input_value("#ai-about")==ABOUT and not pg.evaluate("window.pwned"),"shown again as text, not as markup")
        ok(ABOUT in ask(pg),"sent with the question")
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"fits a 400px phone")
        pg.gh.put_text("data/config.json",json.dumps({**pg.gh.load_json("config"),"assistant":{"about":"من جهاز تاني"}},ensure_ascii=False))
        pg.reload(); pg.wait_for_timeout(1500); pg.tab("settings")
        ok(pg.input_value("#ai-about")=="من جهاز تاني","what another device saved is read")
        pg.fill("#ai-about",""); pg.press("#ai-about","Tab"); pg.wait_for_timeout(1600)
        ok(stored(pg)=="","clearing it saves the empty text")
        pg.context.route("https://generativelanguage.googleapis.com/**",gem)
        ok("بكلامه" not in ask(pg),"cleared: nothing sent")
done()
