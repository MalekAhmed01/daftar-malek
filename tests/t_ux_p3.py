# the small (P3) findings of the whole-app UI/UX review (#32), without the wording ones (#101)
import json
from harness import *
from playwright.sync_api import Browser
_new=Browser.new_context; PHONE=[False]
Browser.new_context=lambda self,**k:_new(self,**({**k,"has_touch":True,"is_mobile":True} if PHONE[0] else k))
AX=open(S+"/npmm/node_modules/axe-core/axe.min.js",encoding="utf8").read()
NESTED="axe.run({include:[['#view']]},{runOnly:['nested-interactive','aria-allowed-attr']}).then(r=>r.violations.map(v=>v.id+':'+v.nodes.length))"
SMALL="""()=>[...document.querySelectorAll('#segs button,.chip,.fold,.h-link,.mini,.jp-nav,.hb-seg button,.mny-ab,.rt-l,.rt,.rt-done,.qa-t,.ai-fab,.k-ic,.kb-chip,.lab-chip,.hint-chip,.c-today,.sub-tg,.sw,.dnav button,#hd-more,.s-open,#view summary,.set-page button,.late-all')]
 .filter(e=>e.getClientRects().length&&!e.closest('#side')).map(e=>{const r=e.getBoundingClientRect();return r.height<43.5||r.width<43.5?e.className+' '+e.textContent.trim().slice(0,20)+' '+Math.round(r.width)+'x'+Math.round(r.height):null}).filter(Boolean)"""
shown=lambda pg,s:pg.evaluate("s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).map(e=>e.innerText.trim())",s)
def go(pg,v): pg.evaluate("v=>goView(v)",v); pg.wait_for_timeout(200)

VIDEOS=json.dumps({'v1':{'title':'فيديو تجريبي','status':'idea','order':1,'f':{},'createdAt':1}},ensure_ascii=False)

# 6) the title says which of the three day pages is open
for phone,w in ((True,390),(False,1280)):
    PHONE[0]=phone
    with page(w,844) as pg:
        for v,n in (("today","اليوم"),("upcoming","القادم"),("all","الكل"),("area:study","الكل"),("today","اليوم")):
            go(pg,v); t=pg.inner_text("#view-title"); ok(t==n,f"{w}: title of {v}: {t}")

# 8) dragging is offered where there is something to drag with
for phone,w in ((True,390),(False,1280)):
    PHONE[0]=phone
    with page(w,844) as pg:
        go(pg,"files"); pg.wait_for_selector(".lib-empty")
        t=pg.inner_text(".lib-empty"); ok(("اسحب" in t)!=phone and "دوس" in t,f"{w} touch={phone}: files: {t[:60]}")
        go(pg,"content"); pg.wait_for_selector(".ct-empty")
        t=pg.locator(".ct-empty").first.inner_text(); ok(("اسحب" in t)!=phone and "+" in t,f"{w} touch={phone}: empty column: {t}")

# 9) month and year arrows are drawn, not typed
PHONE[0]=True
with page(390,844) as pg:
    for v,sel in (("habits","[data-hbm='-1'],[data-hbm='1']"),("money","[data-mnymv],[data-mnyy]")):
        pg.evaluate("ldTab='sheets'"); go(pg,v); pg.wait_for_selector(sel.split(",")[0],state="attached")
        r=pg.evaluate("s=>[...document.querySelectorAll(s)].map(e=>[e.textContent.trim(),!!e.querySelector('svg'),e.getAttribute('aria-label')])",sel)
        ok(r and all(t=="" and s and l for t,s,l in r),f"{v}: arrows are drawings with names: {r}")

# 10) phone: tabs, filters and group titles are a finger's size
    pg.evaluate("col.doc('late1').set({title:'x',area:'study',status:'open',planDate:plusDays(today(),-3),createdAt:Date.now(),pri:'blue'})"); pg.wait_for_timeout(300)
    for v in ("today","upcoming","all","week","proj","notes","journal","money","habits","focus","files","settings","clients"):
        go(pg,v); s=pg.evaluate(SMALL); ok(s==[],f"{v}: every control is 44px: {s[:6]}")

# 13) the button that moves everything late says what it does
    go(pg,"today"); pg.wait_for_selector(".late-all .la-t",state="attached")
    t=shown(pg,".late-all .la-t"); ok(t==["كلهم للنهارده"],f"the words are on the screen: {t}")
    i,l=pg.locator(".late-all .la-i").first.bounding_box(),pg.locator(".late-all .la-t").first.bounding_box(); ok(abs((i["y"]+i["height"]/2)-(l["y"]+l["height"]/2))<6,f"the drawing and the words are on one line {i} {l}")
    gap=i["y"] and abs(i["x"]-l["x"])-(l["width"] if l["x"]<i["x"] else i["width"]); ok(gap>=4,f"a space between the drawing and the words: {gap}")
    w=pg.evaluate("[document.documentElement.scrollWidth,innerWidth]"); ok(w[0]<=w[1],f"no sideways scroll {w}")
    go(pg,"settings"); k=pg.evaluate("[...document.querySelectorAll('.set-page .kx')].map(b=>b.getBoundingClientRect()).filter(r=>r.width).map(r=>r.height/r.width)")
    ok(not k or max(k)<1.6,f"the small cross of a chip is not stretched: {k[:3]}")

# 11) after saving a countdown, the message does not sit on the card's buttons
with page(390,844) as pg:
    pg.tab("settings"); pg.check("#cdn-on"); ok(until(pg,"cdnOn===true"),"countdown on"); go(pg,"countdown")
    pg.evaluate("()=>{cdnItems=[...Array(8)].map((_,i)=>({id:'c'+i,t:'موعد '+i,d:'2030-01-01',time:'',rep:'',unit:'d',bg:'sage',pin:false}));render()}")
    for i in (0,3,7):
        # the card's buttons start where the message will be
        pg.evaluate("i=>{const b=document.querySelector(`[data-cdn-edit='c${i}']`);scrollBy(0,b.getBoundingClientRect().top-(innerHeight-120))}",i); pg.wait_for_timeout(100)
        pg.evaluate("i=>document.querySelector(`[data-cdn-edit='c${i}']`).click()",i); pg.wait_for_selector("#cdn-form")
        pg.click("#cdn-form button[type=submit]"); pg.wait_for_selector(".toast:has-text('اتحفظ')"); pg.wait_for_timeout(100)
        hit=pg.evaluate("i=>{const t=[...document.querySelectorAll('.toast')].find(e=>e.textContent.includes('اتحفظ')).getBoundingClientRect();return [...document.querySelector(`[data-cdn-card='c${i}']`).querySelectorAll('.cdn-ed')].map(b=>b.getBoundingClientRect()).filter(r=>r.bottom>t.top&&r.top<t.bottom&&r.right>t.left&&r.left<t.right).map(r=>[r.top,r.bottom])}",i)
        ok(hit==[],f"card {i}: nothing under the message {hit}")

# 12) a content card is not a button with a button inside it
for phone,w in ((True,390),(False,1280)):
    PHONE[0]=phone
    with page(w,844) as pg:
        pg.gh.put_text("data/videos.json",VIDEOS,"seed"); pg.reload(); until(pg,"loaded")
        go(pg,"content"); pg.wait_for_selector(".ct-card"); pg.evaluate(AX)
        r=pg.evaluate(NESTED); ok(r==[],f"{w}: axe {r}")
        # WebKit does not cut the lines of a button: the lines are cut on a box inside it
        c=pg.evaluate("(()=>{const e=document.querySelector('.ct-card button.ct-t>span');return e&&getComputedStyle(e).webkitLineClamp})()"); ok(c=="4",f"{w}: a long title is cut at four lines inside the button: {c}")
        pg.locator(".ct-card button.ct-t").first.focus(); o=pg.evaluate("(()=>{pgx=document.activeElement;const c=getComputedStyle(pgx);return [c.outlineStyle,parseFloat(c.outlineWidth)]})()"); pg.keyboard.press("Shift+Tab"); pg.keyboard.press("Tab")
        o=pg.evaluate("(()=>{const c=getComputedStyle(document.activeElement);return [c.outlineStyle,parseFloat(c.outlineWidth)]})()"); ok(o[0]=="solid" and o[1]>=2,f"{w}: the title has the app's focus ring: {o}")
        al=pg.locator(".ct-card button.ct-t").first.evaluate("e=>getComputedStyle(e).textAlign"); ok(al=="right",f"{w}: the title sits on the right: {al}")
        b=pg.locator(".ct-card button.ct-t").first; vid=b.evaluate("e=>e.closest('.ct-card').dataset.vid")
        b.focus(); pg.keyboard.press("Enter"); ok(until(pg,f"ctOpenId==='{vid}'"),f"{w}: Enter on the title opens the video")
        pg.evaluate("ctClose()"); pg.wait_for_timeout(200)
        pg.click(f".ct-card[data-vid='{vid}']",position={"x":20,"y":8}); ok(until(pg,f"ctOpenId==='{vid}'"),f"{w}: a click on the card still opens it")
        pg.evaluate("ctClose()"); pg.wait_for_timeout(200)
        pg.click("[data-ctpick]"); pg.wait_for_timeout(200); pg.click(f".ct-card[data-vid='{vid}'] .ct-t"); pg.wait_for_timeout(200)
        p=pg.get_attribute(f".ct-card[data-vid='{vid}'] .ct-t","aria-pressed"); ok(p=="true",f"{w}: choosing marks the button: {p}")
        r=pg.evaluate(NESTED); ok(r==[],f"{w}: axe while choosing {r}")
done()
