# the five P2 findings of the whole-app UI/UX review (#32): routine label, keyboard hint, note chips, timer title, a new week view
from harness import *
from playwright.sync_api import Browser
_new=Browser.new_context; PHONE=[False]
Browser.new_context=lambda self,**k:_new(self,**({**k,"has_touch":True,"is_mobile":True} if PHONE[0] else k))
# removed as the page opens: removed before a reload, the page that is closing could still save it again
NO_COPY="Object.keys(localStorage).filter(k=>k.includes('cache')).forEach(k=>localStorage.removeItem(k))"
STORES=({},{"build":SB_BUILD})   # the GitHub notebook, and an account
ROUT="routineItems=[{id:'a',t:'الفجر'},{id:'b',t:'رياضة'}];render()"
def empty(pg):
    for f in list(pg.gh.files):
        if f.startswith("data/") and f!="data/config.json": pg.gh.put_text(f,"{}")
    pg.reload()
    until(pg,"loaded&&arrived.tasks&&arrived.focus&&arrived.routine")

# 1) computer: nothing fades the routine label
for w in (1280,960):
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
    ok(abs(box(".kpage .k-find")["y"]-box(".kpage>.kbar")["y"])<12,"search stays beside the chips")
    for n in ("الأرشيف","المحذوفات"): ok(pg.locator(".kpage>.kbar").get_by_role("button",name=n).is_visible(),f"the drawing keeps its name: {n}")
    size=pg.locator(".kpage>.kbar [data-klabels]").bounding_box(); ok(size["width"]>=44 and size["height"]>=44,f"the labels button is a finger's size {size}")
    h=pg.evaluate("[...document.querySelectorAll('.kpage>.kbar>*')].map(e=>e.getBoundingClientRect().height)"); ok(min(h)>=44 and len(set(h))==1,f"the chips of the row have one height, a finger's: {h}")
    word="(()=>{const s=document.querySelector('.kpage>.kbar [data-labfilter=__arch] span'),r=s.getBoundingClientRect();return r.width>10&&r.height>10&&s.textContent})()"
    ok(pg.evaluate(word)==False,"closed, the archive is a drawing")
    pg.click(".kpage>.kbar [data-labfilter=__arch]"); pg.wait_for_timeout(200); ok(pg.evaluate(word)=="الأرشيف",f"open, the archive says its name: {pg.evaluate(word)}")
    pg.click(".kpage>.kbar [data-labfilter='']"); pg.wait_for_timeout(200)
    for i in range(6):
        pg.evaluate("i=>notesCol.doc('l'+i).set({title:'x',text:'x',color:'',labels:['تصنيف طويل رقم '+i],pinned:false,area:'',review:false,resolved:false,by:'malek',d:today(),createdAt:Date.now()-i})",i)
    pg.wait_for_timeout(500)
    w=pg.evaluate("[document.documentElement.scrollWidth,innerWidth]"); ok(w==[390,390],f"many labels do not widen the page: {w}")

with page(360,780) as pg:
    pg.evaluate("notes.slice().forEach(n=>notesCol.doc(n.id).delete())"); pg.wait_for_timeout(200)
    pg.evaluate("[...Array(13)].forEach((_,i)=>notesCol.doc('u'+i).set({title:'x',text:'x',color:'',labels:[],pinned:false,area:'',review:false,resolved:i>0,by:'malek',d:today(),createdAt:Date.now()-i}))"); pg.tab("notes"); pg.wait_for_selector(".kpage>.kbar small")
    r=pg.evaluate("(()=>{const k=document.querySelector('.kpage>.kbar');return [k.scrollWidth,k.clientWidth]})()"); ok(r[0]<=r[1],f"a small phone and 12 archived notes: the row still fits {r}")

# 4) an English title on the timer is cut at its end, not its start
with page(390,844) as pg:
    pg.evaluate("col.doc('en1').set({title:'Prepare the long English lesson about networks',area:'study',status:'open',planDate:today(),createdAt:Date.now(),pri:'blue'})"); pg.wait_for_timeout(300)
    pg.tab("focus"); pg.select_option("#view select",value="en1"); pg.click("#view >> text=ابدأ 25 دقيقة"); pg.tab("today")
    pg.wait_for_selector(".pomo-what")
    s=pg.evaluate("(()=>{const e=document.querySelector('.pomo-nm'),c=getComputedStyle(e);return [c.direction,c.textAlign]})()")
    ok(s==["ltr","right"],f"the timer's title reads in its own direction, on the right: {s}")
    pg.evaluate("pomo.doneAt=Date.now();paintPomo()"); pg.wait_for_timeout(200)
    s2=pg.evaluate("(()=>{const e=document.querySelector('.pomo-nm');return e&&[getComputedStyle(e).direction,e.textContent.startsWith('Prepare'),getComputedStyle(document.querySelector('.pomo-what small')).direction]})()")
    ok(s2==["ltr",True,"rtl"],f"after the session too, and the Arabic line stays right to left: {s2}")

# a computer: the longest title takes three lines at most, and the line under it stays
PHONE[0]=False
with page(1280,720) as pg:
    pg.evaluate("()=>{pomo={id:'',title:'x',kind:'focus',start:Date.now(),len:1500000};goView('today');paintPomo()}")
    # the font of this weight may still be on its way, and a line is lower in the one that stands in until it arrives: 20 and not 22, so three lines looked like more
    line=pg.evaluate("async()=>{const e=document.querySelector('.pomo-nm');e.offsetHeight;await document.fonts.ready;return e.offsetHeight}")
    for done_ in (False,True):
        pg.evaluate("d=>{pomo={id:'',title:'Prepare the long lesson about networks and routers '.repeat(4).slice(0,160),kind:'focus',start:Date.now(),len:1500000,...(d?{doneAt:Date.now()}:{})};goView('today');paintPomo()}",done_); pg.wait_for_timeout(150)
        m=pg.evaluate("(()=>{const e=document.querySelector('.pomo-nm'),w=document.querySelector('.pomo-what'),s=w.querySelector('small');return [e.offsetHeight,s.getBoundingClientRect().bottom<=w.getBoundingClientRect().bottom+1]})()")
        ok(line*2<m[0]<=line*3+2 and m[1],f"done={done_}: a 160 letter title is three lines and the line under it shows: {m}")

# 5) a notebook with nothing done: a first step, no red zeros and no empty bars
for store in STORES:
  with page(1280,800,init=NO_COPY,**store) as pg:
      empty(pg); pg.evaluate(ROUT); pg.tab("week"); pg.wait_for_timeout(300)
      ok(pg.locator("#view .tb-bars").count()==0,"no empty bars")
      ok(pg.locator("#view .wrow.zero").count()==0,"nothing is painted as missed")
      ok(pg.locator("#view [data-nav=today]").count()==1 and "أول مهمة" in pg.inner_text("#view"),"it says the first step")
      ok("لم يتم تعليم" in pg.inner_text("#view"),"the routine has arrived by itself, and says its first step")
      pg.locator("#view [data-trend=focus]").click(); pg.wait_for_timeout(200)
      ok(pg.locator("#view .tb-bars").count()==0 and "لا يوجد وقت تركيز" in pg.inner_text("#view"),"focus time: a first step too, no empty bars")
      ok(pg.locator("#view [data-nav=today]").count()==1,"focus time: the routine's own button opens today")
      pg.locator("#view [data-trend=tasks]").click(); pg.wait_for_timeout(200)
      pg.evaluate("routineItems=[];render()"); ok("الروتين الثابت" not in pg.inner_text("#view"),"no routine items: no bare heading")
      pg.evaluate(ROUT); pg.evaluate("arrived.routine=false;render()"); ok("لم يتم تعليم" not in pg.inner_text("#view"),"routine not loaded yet: nothing is claimed")
      pg.evaluate("arrived.routine=true;render()")
      pg.locator("#view [data-nav=today]").first.click(); pg.wait_for_timeout(300); ok(pg.evaluate("view")=="today","the button opens today")
      # with one task done the chart is back; with one old routine mark the zeros are real
      pg.evaluate("col.doc('d1').set({title:'x',area:'work',status:'done',doneDate:today(),doneAt:Date.now(),planDate:today(),createdAt:Date.now(),pri:'blue'})")
      pg.evaluate("routCol.doc(plusDays(-30)).set({d:plusDays(-30),done:{a:true}})"); pg.wait_for_timeout(400); pg.tab("week"); pg.wait_for_timeout(300)
      ok(pg.locator("#view .tb-bars").count()==1,"the chart shows")
      ok("0/7" in pg.inner_text("#view"),"the routine counts show")
done()
