# the five P2 findings of the whole-app UI/UX review (#32): routine label, keyboard hint, note chips, timer title, a new week view
from harness import *
from playwright.sync_api import Browser
_new=Browser.new_context; PHONE=[False]
Browser.new_context=lambda self,**k:_new(self,**({**k,"has_touch":True,"is_mobile":True} if PHONE[0] else k))
ROUT="routineItems=[{id:'a',t:'الفجر'},{id:'b',t:'رياضة'}];render()"
def empty(pg):
    for f in list(pg.gh.files):
        if f.startswith("data/") and f!="data/config.json": pg.gh.put_text(f,"{}")
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(1200)

# 1) computer: nothing fades the routine label
for w in (1280,800):
    with page(w,800) as pg:
        pg.evaluate(ROUT); pg.wait_for_selector(".rt-strip .rt-l",state="attached")
        m=pg.evaluate("getComputedStyle(document.querySelector('.rt-strip')).maskImage")
        ok(m=="none",f"{w}: the routine label is not faded ({m[:40]})")

# 2) the keyboard shortcut is told where there is a keyboard only
for phone,w in ((True,390),(False,1280)):
    PHONE[0]=phone
    with page(w,844) as pg:
        pg.evaluate("document.querySelector('[data-search]').click()"); pg.wait_for_selector("#s-res .s-hint")
        t=pg.inner_text("#s-res .s-hint")
        ok("حرفين" in t and ("Ctrl" in t)!=phone,f"{w} touch={phone}: search hint: {t}")

# 3) phone: the chips are one row and, with no labels, all of them are whole
PHONE[0]=True
with page(390,844) as pg:
    pg.evaluate("notes.slice().forEach(n=>notesCol.doc(n.id).delete())"); pg.wait_for_timeout(200)
    for i,res in enumerate((False,True)):
        pg.evaluate("([i,res])=>notesCol.doc('u'+i).set({title:'ملاحظة',text:'x',color:'',labels:[],pinned:false,area:'',review:false,resolved:res,by:'malek',d:today(),createdAt:Date.now()-i})",[i,res])
    pg.tab("notes"); pg.wait_for_selector(".kpage>.kbar")
    cut=pg.evaluate("[...document.querySelectorAll('.kpage>.kbar>*')].filter(e=>{const r=e.getBoundingClientRect();return r.left<0||r.right>innerWidth||r.left<document.querySelector('.kpage>.kbar').getBoundingClientRect().left-.5}).map(e=>e.textContent.trim())")
    ok(cut==[],f"every chip is whole: {cut}")
    ok(pg.locator(".kpage>.kbar").bounding_box()["height"]<52,"one row")
    ok(pg.get_by_role("button",name="عدّل التصنيفات").is_visible(),"the labels button keeps its name")
    box=lambda s:pg.locator(s).bounding_box()
    ok(box(".kpage .k-find")["y"]>box(".kpage>.kbar")["y"]+20,"search sits under the chips")
    pg.click(".kpage .k-find"); pg.wait_for_timeout(200)
    q,c=box("#k-q"),box(".kpage .kcomp"); ok(q["width"]>300 and (q["y"]>=c["y"]+c["height"]-1 or c["y"]>=q["y"]+q["height"]-1),f"the search box has its own row {q} {c}")
    pg.click(".kpage .kc-open"); pg.wait_for_timeout(300)
    c=box(".kpage .kcomp"); ok(c["width"]>330,f"writing a note takes the whole width ({c['width']})")

# 4) an English title on the timer is cut at its end, not its start
with page(390,844) as pg:
    pg.evaluate("col.doc('en1').set({title:'Prepare the long English lesson about networks',area:'study',status:'open',planDate:today(),createdAt:Date.now(),pri:'blue'})"); pg.wait_for_timeout(300)
    pg.tab("focus"); pg.select_option("#view select",value="en1"); pg.click("#view >> text=ابدأ 25 دقيقة"); pg.tab("today")
    pg.wait_for_selector(".pomo-what")
    s=pg.evaluate("(()=>{const e=document.querySelector('.pomo-what'),c=getComputedStyle(e);return [c.direction,c.textAlign]})()")
    ok(s==["ltr","right"],f"the timer's title reads in its own direction, on the right: {s}")

# 5) a notebook with nothing done: a first step, no red zeros and no empty bars
PHONE[0]=False
with page(1280,800) as pg:
    empty(pg); pg.evaluate(ROUT); pg.tab("week"); pg.wait_for_timeout(300)
    ok(pg.locator("#view .tb-bars").count()==0,"no empty bars")
    ok(pg.locator("#view .wrow.zero").count()==0,"nothing is painted as missed")
    ok(pg.locator("#view [data-nav=today]").count()>=1 and "أول مهمة" in pg.inner_text("#view"),"it says the first step")
    pg.locator("#view [data-nav=today]").first.click(); pg.wait_for_timeout(300); ok(pg.evaluate("view")=="today","the button opens today")
    # with one task done the chart is back; with one old routine mark the zeros are real
    pg.evaluate("col.doc('d1').set({title:'x',area:'work',status:'done',doneDate:today(),doneAt:Date.now(),planDate:today(),createdAt:Date.now(),pri:'blue'})")
    pg.evaluate("routCol.doc(plusDays(-30)).set({d:plusDays(-30),done:{a:true}})"); pg.wait_for_timeout(400); pg.tab("week"); pg.wait_for_timeout(300)
    ok(pg.locator("#view .tb-bars").count()==1,"the chart shows")
    ok("0/7" in pg.inner_text("#view"),"the routine counts show")
done()
