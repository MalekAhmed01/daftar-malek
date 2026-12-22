# 22 Dec: on a computer every date and time field opens the notebook's own picker instead of the browser's grey popup.
# The field keeps its value and events, so everything that reads it works as before. Touch devices keep their own picker.
import datetime
from harness import *
AX=open(S+"/npmm/node_modules/axe-core/axe.min.js",encoding="utf8").read()
T=testclock.today(); day=lambda n:(T+datetime.timedelta(days=n)).isoformat()
NATIVE="window.__n=0;HTMLInputElement.prototype.showPicker=function(){__n++};window.addEventListener('click',e=>{if(e.target.matches&&e.target.matches('input[type=date],input[type=time]'))setTimeout(()=>{window.__stopped=e.defaultPrevented},0)},true)"
val=lambda pg,s:pg.evaluate("s=>document.querySelector(s).value",s)
shown=lambda pg,s:pg.evaluate("s=>{const c=getComputedStyle(document.querySelector(s),'::before').content;return c==='none'?'':document.querySelector(s).dataset.pkv}",s)
now=lambda pg:pg.inner_text("#pk .pk-now").strip()
act=lambda pg:pg.evaluate("document.activeElement.getAttribute('data-pkd')")
def form(pg):
    until(pg,"loaded&&cdnReady"); pg.evaluate("cdnOn=true;goView('countdown')"); pg.click("[data-cdn-add]"); pg.fill("#cdn-t","رحلة")
with page(1280,900,init=NATIVE) as pg:
    form(pg)
    ok("اختار" in shown(pg,"#cdn-d"),"an empty date says it in Arabic")
    pg.click("#cdn-d"); ok(pg.locator("#pk[role=dialog]").count()==1 and until(pg,"window.__stopped===true"),"a click opens our calendar and stops the browser's")
    ok(pg.locator("#pk [data-pkd]").count()==42 and pg.inner_text("#pk .pk-dow span >> nth=0")=="س","six weeks, starting on Saturday")
    ok(pg.get_attribute("#pk [aria-current=date]","data-pkd")==T.isoformat(),"today is marked")
    pg.add_script_tag(content=AX); r=pg.evaluate("axe.run({include:[['#pk']]}).then(r=>r.violations.map(v=>v.id))"); ok(r==[],"axe: calendar %s"%r)
    # keyboard, right to left
    ok(act(pg)==T.isoformat(),"focus starts on today"); pg.keyboard.press("ArrowLeft"); ok(act(pg)==day(1),"left = next day")
    pg.keyboard.press("ArrowRight"); pg.keyboard.press("ArrowRight"); ok(act(pg)==day(-1),"right = the day before")
    pg.keyboard.press("ArrowDown"); ok(act(pg)==day(6),"down = a week later")
    pg.keyboard.press("Tab"); pg.keyboard.press("Shift+Tab"); ok(pg.evaluate("!!document.activeElement.closest('#pk')"),"Tab stays inside")
    pg.keyboard.press("Escape"); ok(pg.locator("#pk").count()==0 and val(pg,"#cdn-d")=="" and pg.locator("#cdn-form").count()==1 and pg.evaluate("document.activeElement.id")=="cdn-d","Escape closes only the calendar, changes nothing, and focus goes back")
    # choosing
    pg.click("#cdn-d"); pg.click(f"#pk [data-pkd='{day(3)}']")
    ok(val(pg,"#cdn-d")==day(3) and pg.locator("#pk").count()==0 and pg.evaluate("cdnDraft.d")==day(3),"choosing a day writes it and closes")
    ok(str((T+datetime.timedelta(days=3)).year) in shown(pg,"#cdn-d") and pg.locator("#cdn-prev .cdn-tile").count()==1,"the field shows it in Arabic and the preview follows")
    # far away years: month title -> months -> years
    pg.click("#cdn-d"); pg.click("#pk .pk-ttl"); ok(pg.locator("#pk [data-pkm]").count()==12,"the title opens the months")
    pg.click("#pk .pk-ttl"); pg.click("#pk [data-pknav='-1']"); y=int(pg.get_attribute("#pk [data-pky] >> nth=0","data-pky")); ok(y<T.year-11,"then the years, a page at a time (%d)"%y)
    pg.click(f"#pk [data-pky='{y}']"); pg.click("#pk [data-pkm='2']"); pg.click(f"#pk [data-pkd='{y}-02-10']"); ok(val(pg,"#cdn-d")==f"{y}-02-10","three clicks to a day long ago")
    pg.click("#cdn-d"); pg.click("#pk [data-pkclear]"); ok(val(pg,"#cdn-d")=="" and "اختار" in shown(pg,"#cdn-d"),"«امسح» empties it")
    pg.click("#cdn-d"); pg.click("#pk [data-pktoday]"); ok(val(pg,"#cdn-d")==T.isoformat(),"«النهارده»")
    # time
    pg.click("#cdn-h"); ok(pg.locator("#pk [data-pkh]").count()==12 and pg.locator("#pk [data-pkmi]").count()==12,"hours and minutes, all visible")
    r=pg.evaluate("axe.run({include:[['#pk']]}).then(r=>r.violations.map(v=>v.id))"); ok(r==[],"axe: time %s"%r)
    pg.click("#pk [data-pkh='4']"); ok(now(pg)=="4:00 م" and val(pg,"#cdn-h")=="","4 = 4 in the afternoon, not written yet")
    pg.click("#pk [data-pkap='0']"); pg.click("#pk [data-pkmi='30']"); ok(now(pg)=="4:30 ص","ص and 30")
    pg.fill("#pk .pk-mi","47"); ok(now(pg)=="4:47 ص","any minute can be typed")
    pg.click("#pk [data-pkh='12']"); ok(now(pg)=="12:47 ص","12 ص is midnight"); pg.click("#pk [data-pkap='1']"); ok(now(pg)=="12:47 م","12 م is noon")
    pg.click("#pk [data-pkok]"); ok(pg.locator("#pk").count()==0 and val(pg,"#cdn-h")=="12:47" and pg.evaluate("cdnDraft.time")=="12:47" and "12:47" in shown(pg,"#cdn-h"),"«تمام» closes, the field shows it")
    pg.click("#cdn-h"); pg.click("#pk [data-pkh='7']"); pg.keyboard.press("Escape"); ok(val(pg,"#cdn-h")=="12:47","Escape leaves the old time")
    pg.click("#cdn-h"); pg.click("#pk [data-pkh='12']"); pg.click("#pk [data-pkap='0']"); pg.click("#cdn-t"); ok(val(pg,"#cdn-h")=="00:47","a click outside keeps the time that was chosen")
    # keyboard users can still type the date in the field itself
    pg.focus("#cdn-t"); pg.keyboard.press("Tab"); ok(pg.evaluate("document.activeElement.id")=="cdn-d" and shown(pg,"#cdn-d")=="","reached with Tab, the field itself shows for typing")
    pg.keyboard.press("Alt+ArrowDown"); ok(pg.locator("#pk").count()==1,"Alt+Down opens the calendar"); pg.keyboard.press("Escape")
    # click outside
    pg.click("#cdn-d"); pg.click("#cdn-t"); ok(pg.locator("#pk").count()==0 and pg.evaluate("document.activeElement.id")=="cdn-t","a click outside closes it and lands where it was meant to")
    pg.click("#cdn-form button[type=submit]"); ok(until(pg,"cdnItems.length===1"),"saved")
    # inside a menu, which closes on any click outside itself
    pg.tab("today"); pg.click("#qa-daybtn"); pg.click("#qa-date-in"); pg.click("#pk [data-pknav='1']"); ok(pg.locator("#pk").count()==1 and pg.locator("#qa-date-in").count()==1,"in the quick-add menu: moving a month keeps both open")
    pg.keyboard.press("Escape"); ok(pg.locator("#pk").count()==0 and pg.locator("#qa-date-in").count()==1,"Escape closes the calendar, not the menu")
    pg.click("#qa-date-in"); ok(T.day==1 or pg.locator(f"#pk [data-pkd='{day(-1)}']").is_disabled(),"a day before min cannot be chosen")
    pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter"); ok(until(pg,"qaDaySel==='%s'"%day(7)),"a day chosen from there reaches quick add")
    # the editor's deadline, opened by its button
    pg.evaluate("openEditor(tasks.find(t=>t.status!=='done'&&!t.due&&!t.parentId))"); (None if pg.is_visible("#ed-due-b") else pg.click("#ed-more-b")); pg.click("#ed-due-b"); ok(pg.locator("#pk").count()==1 and pg.evaluate("__n")==0,"the deadline button opens it too")
    pg.click(f"#pk [data-pkd='{T.isoformat()}']"); ok(val(pg,"#f-due")==T.isoformat() and "ديدلاين" in pg.inner_text("#ed-due-t") and pg.locator("#overlay").is_visible(),"the deadline is set, the editor stays open")
# what is under the open popup stays as it is: a redraw, a scroll, a wrong minute (full review, 22 Dec)
TIMERS=";window.__iv=[];const _si=window.setInterval;window.setInterval=(f,ms,...a)=>{if(ms===30000)__iv.push(f);return _si(f,ms,...a)}"
with page(1280,600,init=NATIVE+TIMERS) as pg:
    until(pg,"loaded&&cdnReady"); pg.set_default_timeout(10000)
    pg.evaluate("d=>db.collection('meetings').doc('m1').set({title:'قديم',date:d,time:'20:00'})",day(1)); pg.tab("today"); until(pg,"meetings.length===1"); pg.click("[data-meetedit]")
    pg.fill("#me-title","جديد"); pg.click("#me-time"); pg.evaluate("__iv.forEach(f=>f())"); ok(pg.locator("#pk").count()==1 and val(pg,"#me-title")=="جديد","the 30-second redraw waits while a field's popup is open")
    pg.click("#pk [data-pkh='9']"); pg.click("#pk [data-pkok]"); ok(val(pg,"#me-time")=="21:00","9 in the evening")
    pg.click("#me-time"); pg.evaluate("window.__old=document.querySelector('#me-time');render()"); ok(pg.evaluate("__old!==document.querySelector('#me-time')&&!!document.activeElement.closest('#pk')") and val(pg,"#me-time")=="21:00","a redraw under the popup keeps the time not saved yet, and the focus in the popup")
    pg.click("#pk [data-pkh='7']"); pg.click("#pk [data-pkok]"); ok(val(pg,"#me-time")=="19:00","and what is chosen after it lands in the new field")
    pg.click("#me-time"); pg.fill("#pk .pk-mi","75"); pg.keyboard.press("Enter"); ok(pg.locator("#pk").count()==1 and pg.get_attribute("#pk .pk-mi","aria-invalid")=="true" and "59" in now(pg),"minute 75: it says so and does not save something else")
    pg.click("#pk [data-pkok]"); ok(pg.locator("#pk").count()==1 and val(pg,"#me-time")=="19:00","«تمام» does not either"); pg.fill("#pk .pk-mi","20"); pg.keyboard.press("Enter"); ok(val(pg,"#me-time")=="19:20","corrected, it saves")
    pg.click("#me-time"); pg.evaluate("document.querySelector('.meet-ed').remove()"); ok(until(pg,"!document.querySelector('#pk')"),"the field went away: so does its popup"); pg.evaluate("meetEdit='';render()")
    pg.add_style_tag(content="#view{min-height:3000px}"); pg.click("#qa-daybtn"); pg.click("#qa-date-in"); pg.mouse.move(1000,500); pg.mouse.wheel(0,40); pg.wait_for_timeout(200)
    ok(pg.evaluate("scrollY>0") and pg.locator("#pk").count()==1 and pg.locator("#qa-date-in").count()==1,"scrolling the page closes neither the calendar nor the menu under it"); pg.keyboard.press("Escape"); pg.keyboard.press("Escape")
    # a redraw that waits for typing waits for the popup too
    form(pg); pg.click("#cdn-d"); pg.evaluate("pendingRender=true;window.__f=document.querySelector('#cdn-form');view='projects'"); pg.keyboard.press("ArrowLeft"); pg.click("#pk .pk-ttl"); pg.wait_for_timeout(100); ok(pg.evaluate("pendingRender&&__f.isConnected"),"a waiting redraw keeps waiting while the popup is open"); pg.evaluate("pendingRender=false;view='countdown'"); pg.keyboard.press("Escape")
    # typing, a wrong year, pressing the opener again, a screen reader
    pg.focus("#cdn-t"); pg.keyboard.press("Tab"); pg.keyboard.type("11112027"); ok(val(pg,"#cdn-d")=="2027-11-11" and shown(pg,"#cdn-d")=="","reached with Tab, the date is typed in the field"); pg.focus("#cdn-t"); pg.click("#cdn-d"); pg.keyboard.type("10102028"); ok(pg.locator("#pk").count()==0 and val(pg,"#cdn-d")=="2028-10-10","digits typed over the open calendar go to the field, none lost")
    pg.fill("#cdn-d","0026-12-25"); pg.focus("#cdn-t"); ok("1926" not in shown(pg,"#cdn-d") and "26" in shown(pg,"#cdn-d"),"a two-digit year is not shown as 1926: "+shown(pg,"#cdn-d"))
    pg.click("#cdn-d"); ok(pg.get_attribute("#pk","aria-modal")=="true","modal for a screen reader, also over the editor"); pg.evaluate("window.__l=document.querySelector('#pk [role=status]')"); pg.click("#pk [data-pknav='1']"); ok(pg.evaluate("__l&&__l.isConnected&&__l.textContent===document.querySelector('#pk .pk-ttl').textContent"),"the new month is announced"); pg.keyboard.press("Escape")
    pg.evaluate("openEditor(tasks.find(t=>t.status!=='done'&&!t.due&&!t.parentId))"); pg.click("#ed-due-b"); n1=pg.locator("#pk").count(); pg.click("#ed-due-b",force=True); ok(n1==1 and pg.locator("#pk").count()==0,"the button that opened it closes it")
with page(1280,360) as pg:
    until(pg,"loaded"); pg.tab("today"); pg.click("#qa-daybtn"); pg.click("#qa-date-in"); b=pg.locator("#pk").bounding_box(); pg.mouse.move(b["x"]+100,b["y"]+150); pg.mouse.wheel(0,200); pg.wait_for_timeout(200); ok(pg.locator("#pk").count()==1 and pg.evaluate("document.querySelector('#pk').scrollTop>0"),"a short window: the calendar scrolls inside")
for w,h in ((400,700),(1280,420)):
    with page(w,h,scheme="dark") as pg:
        form(pg)
        ok(pg.evaluate("(()=>{const [a,b]=['#cdn-d','#cdn-h'].map(s=>document.querySelector(s).getBoundingClientRect());return a.left>=b.right||b.top>=a.bottom})()"),"%d: the date and time fields do not overlap"%w)
        ok(pg.evaluate("getComputedStyle(document.querySelector('#cdn-d'),'::before').direction")=="rtl","the date in the field reads right to left (25 ديسمبر 2026)")
        for f in ("#cdn-d","#cdn-h"):
            pg.locator(f).scroll_into_view_if_needed(); pg.click(f); r=pg.evaluate("(r=>[r.left,r.top,innerWidth-r.right,innerHeight-r.bottom])(document.querySelector('#pk').getBoundingClientRect())")
            ok(min(r)>=0,"%s fits on %dx%d %s"%(f,w,h,[round(x) for x in r])); pg.keyboard.press("Escape")
with page(400,800,init=NATIVE+";const _m=window.matchMedia;window.matchMedia=q=>q==='(pointer:fine)'?{matches:false,addEventListener(){}}:_m.call(window,q)") as pg:
    form(pg); pg.click("#cdn-d"); ok(pg.locator("#pk").count()==0 and until(pg,"window.__stopped===false"),"on a touch screen the phone's own picker stays")
    pg.fill("#cdn-d",day(2)); ok(shown(pg,"#cdn-d")=="" and pg.evaluate("cdnDraft.d")==day(2),"and the field is the phone's own")
done()
