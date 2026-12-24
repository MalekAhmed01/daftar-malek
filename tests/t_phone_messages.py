from harness import *
# messages on a phone: why a save failed (#143), the toast above the bottom bar and the timer (#144), the countdown form's errors next to
# their field (#145), and «اتحفظت في النوتس» only when it was (#92)
# (#22) on a computer the bar is at the foot of the side list, beside the toast: only what overlaps it in both directions covers it
FREE="""()=>{const t=document.getElementById('toast').getBoundingClientRect(),o=[...document.querySelectorAll('#tabs,#pomo')].filter(e=>e.checkVisibility()).map(e=>e.getBoundingClientRect());
  return {ok:t.height>0&&t.top>=0&&o.every(r=>t.bottom<=r.top||t.top>=r.bottom||t.right<=r.left||t.left>=r.right),toast:[Math.round(t.top),Math.round(t.bottom)],bars:o.map(r=>[Math.round(r.top),Math.round(r.bottom)])}}"""
for w,h in ((360,740),(390,844),(800,900),(1280,720)):
    with page(w,h) as pg:
        for what in ("no timer","timer","timer finished"):
            if what=="timer": pg.evaluate("startPomo('d1018-3')")
            if what=="timer finished": pg.evaluate("()=>{pomo.doneAt=Date.now();savePomo();paintPomo()}")
            pg.wait_for_timeout(250); pg.evaluate("toast('التاسك خلص، والرسالة دي طويلة شوية عشان تبقى سطرين على الموبايل',()=>{})")
            r=pg.evaluate(FREE); ok(r["ok"],f"{w} {what}: the toast covers neither the bar nor the timer {r}")
with page(390,844) as pg:
    until(pg,"document.getElementById('sync').hidden"); pg.gh.offline=True
    pg.fill("#qa-title","تاسك من غير نت"); pg.press("#qa-title","Enter")
    ok(until(pg,"document.getElementById('toast').innerText.includes('مش متصل')&&!document.getElementById('toast').hidden",15000),"the reason shows by itself")
    pg.wait_for_timeout(3500); ok(pg.is_visible("#toast"),"and stays long enough to read")
    b=pg.get_by_role("button",name="مش متصل"); ok(b.count()==1 and b.get_attribute("aria-disabled")=="false","the red mark is a button whose name is the reason")
    pg.evaluate("document.querySelector('#hd-more').focus()"); seen=False
    for _ in range(12):
        pg.keyboard.press("Shift+Tab"); seen=seen or pg.evaluate("document.activeElement.id")=="sync"
        if seen: break
    ok(seen,"the keyboard reaches it")
    if seen: pg.gh.offline=False; pg.keyboard.press("Enter"); ok(until(pg,"document.getElementById('toast').innerText.includes('بيحاول تاني')"),"and Enter tries again")
    ok(until(pg,"document.getElementById('sync').hidden",15000),"it goes when the save works")
    ok(pg.evaluate("document.getElementById('sync-say').textContent")=="" ,"and nothing is left to read out")
    pg.evaluate("setSync('busy','بيحفظ…')"); ok(pg.get_attribute("#sync","aria-disabled")=="true" and pg.evaluate("document.getElementById('sync').tabIndex")==-1,"while saving there is nothing to press")
    ok(pg.evaluate("document.getElementById('sync-say').textContent")=="","and a screen reader is not told about every save")
    pg.evaluate("setSync('err','مش متصل، هيحاول تاني')"); ok("مش متصل" in pg.evaluate("document.getElementById('sync-say').textContent") and pg.get_attribute("#sync-say","role")=="status","a failure is read out, on a computer too")
SHOWN="""id=>{const e=document.getElementById(id),r=e&&e.getBoundingClientRect();if(!r||!r.height||r.top<0||r.bottom>innerHeight)return false;const t=document.elementFromPoint(r.left+r.width-4,r.top+r.height/2);return e===t||e.contains(t)}"""
with page(390,844) as pg:
    pg.evaluate("cdnOn=true;cdnReady=true;goView('countdown')"); pg.click("[data-cdn-add]"); pg.evaluate("window.scrollTo(0,1e6)")
    pg.click("#cdn-form button[type=submit]"); pg.wait_for_timeout(200)
    ok(pg.evaluate(SHOWN,"cdn-t-err") and "اسم" in pg.inner_text("#cdn-t-err"),"countdown: the name's message is on the screen, by the name")
    ok(pg.get_attribute("#cdn-t","aria-invalid")=="true" and pg.get_attribute("#cdn-t","aria-describedby")=="cdn-t-err","and belongs to it")
    pg.evaluate("render()"); ok("اسم" in pg.inner_text("#cdn-t-err") and pg.get_attribute("#cdn-t","aria-invalid")=="true","a redraw keeps it")
    pg.fill("#cdn-t","رحلة"); ok(pg.inner_text("#cdn-t-err")=="" and pg.get_attribute("#cdn-t","aria-invalid") is None,"it goes when the name is typed")
    pg.evaluate("window.scrollTo(0,1e6)"); pg.click("#cdn-form button[type=submit]"); pg.wait_for_timeout(200)
    ok(pg.evaluate(SHOWN,"cdn-d-err") and "تاريخ" in pg.inner_text("#cdn-d-err"),"and the same for the date")
with page(1440,900) as pg:
    n=pg.evaluate("notes.length"); pg.evaluate("()=>{window._n=notesCol;notesCol=null}"); pg.fill("#ds-idea","فكرة ما تضيعش"); pg.press("#ds-idea","Enter"); pg.wait_for_timeout(300)
    ok("اتحفظت في النوتس" not in pg.inner_text("#toast") and pg.is_visible("#toast"),"an idea that was not saved is not called saved: "+pg.inner_text("#toast"))
    ok(pg.input_value("#ds-idea")=="فكرة ما تضيعش","and stays in the box")
    pg.evaluate("notesCol=_n"); pg.press("#ds-idea","Enter"); ok(until(pg,"document.getElementById('toast').innerText.includes('اتحفظت في النوتس')") and until(pg,f"notes.length==={n+1}") and pg.input_value("#ds-idea")=="","then it is saved, once")
    pg.tab("notes"); pg.evaluate("()=>{notesCol=null;kcOpen(false)}"); pg.fill("#n-text","نوت ما تضيعش"); pg.evaluate("kcClose()"); pg.wait_for_timeout(300)
    ok("النوت اتحفظت" not in pg.inner_text("#toast") and pg.locator("#n-text").count()==1 and pg.input_value("#n-text")=="نوت ما تضيعش","the same for a new note"); pg.evaluate("notesCol=_n;kc={open:false};render()")
    pg.evaluate("()=>{notesCol=null;kOpen(notes.find(n=>!n.resolved&&!n.items).id);kmD.text='تعديل ما يضيعش';kmPaint();kClose()}"); pg.wait_for_timeout(300)
    ok(pg.locator("#km-text").count()==1 and pg.input_value("#km-text")=="تعديل ما يضيعش","and for an edit in the note window"); pg.evaluate("notesCol=_n")
    pg.gh.offline=True; pg.evaluate("Object.defineProperty(navigator,'onLine',{get:()=>false,configurable:true})"); pg.evaluate("toast('النوت اتحفظت')"); ok("هيتبعت" in pg.inner_text("#toast"),"with no internet a new note is not called saved, only kept here")
done()
