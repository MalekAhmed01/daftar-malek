from harness import *
# #22: the phone has «اليوم، العمل، +، المزيد», the computer has one side list, and every old place opens from its new one.

TABS = "[...document.querySelectorAll('#tabs button')].filter(b=>b.offsetParent).map(b=>(b.getAttribute('aria-label')||b.innerText).trim())"
SEGS = "(()=>{const s=document.getElementById('segs');return !s||s.hidden?[]:[...s.querySelectorAll('button')].map(b=>b.innerText.trim())})()"
ROWS = "[...document.querySelectorAll('#side .nv')].filter(b=>b.offsetParent).map(b=>b.querySelector('.nn').innerText.trim())"
CUR = "[...document.querySelectorAll('#tabs [aria-current=page]')].map(b=>b.dataset.view)"
ALL_ON = "()=>{hbOn=true;mnyOn=true;cdnOn=true;render()}"


def seg(pg, key):
    pg.click(f'#segs [data-nav="{key}"]'); pg.wait_for_timeout(120)


def tab(pg, key):
    pg.click(f'#tabs [data-view="{key}"]'); pg.wait_for_timeout(120)


with page(390, 844) as pg:
    ok(pg.evaluate(TABS) == ["اليوم", "العمل", "إضافة", "المزيد"], "phone bar: " + str(pg.evaluate(TABS)))
    ok(pg.evaluate(SEGS) == ["اليوم", "القادم", "الكل"], "inside «اليوم»: " + str(pg.evaluate(SEGS)))
    seg(pg, "upcoming")
    ok(pg.evaluate("view") == "upcoming" and pg.evaluate("location.hash") == "#/upcoming", "«القادم» opens, with its old address")
    ok(pg.evaluate(CUR) == ["today"] and pg.inner_text("#view-title") == "القادم", "still under «اليوم», the title names the open page")
    seg(pg, "all")
    ok(pg.is_visible("#chips"), "«الكل» has the section filters")
    pg.click('#chips [data-area="study"]'); pg.wait_for_timeout(150)
    ok(pg.evaluate("location.hash") == "#/area/study", "a filter keeps the old section address: " + pg.evaluate("location.hash"))
    ok(pg.evaluate(SEGS) == ["اليوم", "القادم", "الكل"] and pg.get_attribute('#segs [data-nav="all"]', "aria-pressed") == "true", "«الكل» stays marked on a filter")
    pg.go_back(); pg.wait_for_timeout(250)
    ok(pg.evaluate("view") == "all" and pg.evaluate("areaFilter") == "", "back button: from the filter to «الكل»")
    pg.go_back(); pg.wait_for_timeout(250)
    ok(pg.evaluate("view") == "upcoming", "back button: then to «القادم»")
    tab(pg, "today")
    ok(pg.evaluate("view") == "today", "pressing «اليوم» always returns to «اليوم»")

    tab(pg, "work")
    ok(pg.evaluate("view") == "clients" and pg.evaluate(CUR) == ["work"], "«العمل» opens on the clients")
    ok(pg.evaluate(SEGS) == ["العملاء", "المشاريع"] and pg.inner_text("#view-title") == "العمل", "no team, no third button: " + str(pg.evaluate(SEGS)))
    seg(pg, "proj")
    ok(pg.evaluate("view") == "proj" and pg.evaluate("location.hash") == "#/projects", "«المشاريع» opens, with its old address")
    pg.evaluate("goView('project:'+tasks.find(t=>!t.parentId&&subsOf(t.id).length).id)"); pg.wait_for_timeout(150)
    ok(pg.evaluate(CUR) == ["work"] and pg.evaluate(SEGS) == [], "a project page belongs to «العمل», without the switch")
    tab(pg, "work")
    ok(pg.evaluate("view") == "clients", "«العمل» always opens on the clients")
    pg.evaluate("team=[{id:'p1',name:'سارة',sheet:''}];render()"); pg.wait_for_timeout(120)
    ok(pg.evaluate(SEGS) == ["العملاء", "المشاريع", "الفريق"], "a team adds the third button: " + str(pg.evaluate(SEGS)))
    seg(pg, "team")
    ok(pg.evaluate("view") == "team" and pg.evaluate(CUR) == ["work"], "«الفريق» opens")

    tab(pg, "more")
    ok(pg.evaluate(ROWS) == ["الملاحظات", "التركيز", "الأسبوع", "التحليلات", "المشاهدة", "المحتوى", "الإعدادات"], "«المزيد»: " + str(pg.evaluate(ROWS)))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(120)
    pg.evaluate(ALL_ON); tab(pg, "more")
    ok(pg.evaluate(ROWS) == ["الملاحظات", "التركيز", "الأسبوع", "التحليلات", "المشاهدة", "المحتوى", "العادات", "المالية", "العد التنازلي", "الإعدادات"], "9 rows with everything on: " + str(pg.evaluate(ROWS)))
    ok(pg.evaluate("(()=>{const s=document.getElementById('side'),r=s.getBoundingClientRect();return s.scrollHeight<=s.clientHeight+1&&r.top>=0&&r.bottom<=innerHeight+1})()"), "9 rows fit 390x844 without scrolling")
    pg.click('#side [data-nav="notes"]'); pg.wait_for_timeout(150)
    ok(pg.evaluate("view") == "notes" and not pg.is_visible("#side"), "«الملاحظات» opens and the sheet closes")
    ok(pg.evaluate(SEGS) == ["الملاحظات", "اليوميات", "الملفات"] and pg.evaluate(CUR) == ["more"], "the three inside it: " + str(pg.evaluate(SEGS)))
    seg(pg, "journal")
    ok(pg.evaluate("navKey()") == "journal" and pg.evaluate("location.hash") == "#/journal", "the journal opens")
    seg(pg, "files")
    ok(pg.evaluate("navKey()") == "files", "the files open")

    # «+» opens today's quick box, from anywhere, with the keyboard ready
    tab(pg, "more"); pg.click('#side [data-nav="focus"]'); pg.wait_for_timeout(150)
    pg.click('#tabs [data-quickadd]')   # #121: the sheet replaced the jump to today's box
    ok(pg.evaluate("document.activeElement.id") == "cap-title", "«+» opens the quick add sheet")
    pg.keyboard.press("Escape")

    # old addresses
    for h, k in (("#/journal", "journal"), ("#/clients", "clients"), ("#/area/work", "area:work"), ("#/all", "all"), ("#/week", "week"), ("#/upcoming", "upcoming")):
        pg.evaluate("h=>{location.hash=h;dispatchEvent(new PopStateEvent('popstate'))}", h); pg.wait_for_timeout(150)
        ok(pg.evaluate("navKey()") == k, f"old link {h} opens {k}: " + pg.evaluate("navKey()"))

    # the timer bar sits above the bottom bar, and pressing it opens the timer
    tab(pg, "today"); pg.evaluate("startPomo(tasks.find(t=>isOpen(t)).id)"); pg.wait_for_timeout(250)
    ok(pg.evaluate("document.getElementById('pomo').getBoundingClientRect().bottom<=document.getElementById('tabs').getBoundingClientRect().top+1"), "the timer bar is above the bottom bar")
    pg.click("#pomo .pomo-what"); pg.wait_for_timeout(150)
    ok(pg.evaluate("view") == "focus", "pressing the bar opens the timer")

    # hidden sections stay hidden
    pg.evaluate("menuHide=new Set(['notes']);goView('today')"); tab(pg, "more"); pg.click('#side [data-nav="journal"]'); pg.wait_for_timeout(150)
    ok(pg.evaluate(SEGS) == ["اليوميات", "الملفات"], "notes hidden: the row goes to the next of the three: " + str(pg.evaluate(SEGS)))
    pg.evaluate("menuHide=new Set(['notes','journal','files','content','clients','proj']);team=[];goView('today')"); pg.wait_for_timeout(120)
    ok(pg.evaluate(TABS) == ["اليوم", "إضافة", "المزيد"], "clients and projects hidden: no «العمل»: " + str(pg.evaluate(TABS)))
    tab(pg, "more")
    ok(pg.evaluate(ROWS) == ["التركيز", "الأسبوع", "التحليلات", "المشاهدة", "العادات", "المالية", "العد التنازلي", "الإعدادات"], "all three hidden: no notes row: " + str(pg.evaluate(ROWS)))

with page(390, 844) as pg:
    pg.evaluate("menuHide=new Set(['content']);render()"); tab(pg, "more")
    ok(len(pg.evaluate(ROWS)) == 6, "6 rows at the least: " + str(pg.evaluate(ROWS)))

with page(390, 844) as pg:
    pg.evaluate("ghConnectView('')"); pg.wait_for_timeout(120)
    ok(pg.is_hidden("#segs") and pg.is_hidden("#chips"), "the connect screen has no switches")

with page(1280, 900) as pg:
    ok(pg.locator("#rail").count() == 0 and pg.is_visible("#side") and not pg.is_visible("#tabs"), "computer: one side list, no second strip")
    ok(pg.evaluate(ROWS) == ["اليوم", "العمل", "الملاحظات", "التركيز", "الأسبوع", "التحليلات", "المشاهدة", "المحتوى", "الإعدادات"], "side list: " + str(pg.evaluate(ROWS)))
    for k in ("settings", "week", "focus", "clients", "today"):
        pg.tab(k); ok(pg.is_visible("#side"), f"the side list stays on {k}")
    pg.click('#side [data-nav="clients"]'); pg.wait_for_timeout(120)
    ok(pg.get_attribute('#side [data-nav="clients"]', "aria-current") == "page" and pg.evaluate(SEGS) == ["العملاء", "المشاريع"], "«العمل» from the side")
    seg(pg, "proj")
    ok(pg.get_attribute('#side [data-nav="clients"]', "aria-current") == "page", "«العمل» stays marked on the projects")
    pg.click('#side [data-nav="today"]'); pg.wait_for_timeout(120); seg(pg, "all")
    ok(pg.is_visible('#chips [data-area="study"]'), "the section filters show on a computer too")
    # keyboard only
    pg.focus('#segs [data-nav="upcoming"]'); pg.keyboard.press("Enter"); pg.wait_for_timeout(120)
    ok(pg.evaluate("view") == "upcoming", "a switch works from the keyboard")
    ok(pg.evaluate("document.activeElement.dataset.nav") == "upcoming", "and keeps the focus on it")
    pg.click("header .s-menu"); pg.wait_for_timeout(120); ok(pg.is_hidden("#side"), "☰ hides the side list")
    pg.click("header .s-menu"); pg.wait_for_timeout(120); ok(pg.is_visible("#side"), "☰ brings it back")
    # the timer bar lives at the foot of the side list, and covers none of its rows
    pg.evaluate(ALL_ON); pg.evaluate("startPomo(tasks.find(t=>isOpen(t)).id)"); pg.wait_for_timeout(300)
    r = pg.evaluate("(()=>{const s=document.getElementById('side').getBoundingClientRect(),p=document.getElementById('pomo').getBoundingClientRect();return [s.left,s.right,p.left,p.right,p.bottom,innerHeight]})()")
    ok(abs(r[2] - r[0]) <= 2 and abs(r[3] - r[1]) <= 2 and abs(r[4] - r[5]) <= 1, "the bar is inside the side list's column " + str(r))
    pg.evaluate("document.getElementById('side').scrollTop=1e6")
    ok(pg.evaluate("document.querySelector('#side .nv[data-nav=settings]').getBoundingClientRect().bottom<=document.getElementById('pomo').getBoundingClientRect().top+1"), "«الإعدادات» can be scrolled above the bar")
    pg.tab("week"); pg.click("header .s-menu"); pg.wait_for_timeout(150)
    ok(pg.evaluate("document.getElementById('pomo').getBoundingClientRect().width>innerWidth-2"), "side list hidden: the bar is across the page")

# from the review
with page(1280, 900, init="localStorage.setItem('listsHidden','1');localStorage.setItem('test:listsHidden','1')") as pg:
    ok(pg.is_visible("#side"), "someone who had hidden the old lists still gets the side list, the only menu now")
    fab = "Math.round(document.getElementById('ai-fab').getBoundingClientRect().bottom)"
    before = pg.evaluate(fab)
    pg.evaluate("startPomo(tasks.find(t=>isOpen(t)&&t.title.length>12).id)"); pg.wait_for_timeout(250)
    pg.evaluate("()=>{pomo.doneAt=Date.now();savePomo();paintPomo()}"); pg.wait_for_timeout(300)
    ok(pg.evaluate(fab) == before, "the bar is in the side list, so the assistant button stays where it was")
    ok(pg.evaluate("(()=>{const w=document.querySelector('#pomo .pomo-what'),p=document.getElementById('pomo-in');return w.getBoundingClientRect().width>=p.getBoundingClientRect().width-2})()"), "in the side list the bar's text has its own row, so the task's name can be read")
    pg.evaluate("menuHide=new Set(['focus']);paintPomo()")
    ok(pg.evaluate("document.querySelector('#pomo .pomo-what').tagName") == "DIV", "timer section hidden: the bar's text is not a button")

with page(390, 844) as pg:
    pg.evaluate("goView('week');loaded=false;render()"); pg.click("#tabs [data-quickadd]"); pg.wait_for_timeout(100)
    ok(pg.is_visible("#toast") and "التحميل" in pg.inner_text("#toast"), "«+» before the notebook has loaded says so")
    pg.evaluate("loaded=true;goView('week');ghConnectView('')"); pg.click("#tabs [data-quickadd]"); pg.wait_for_timeout(100)
    ok(pg.evaluate("view") == "week", "«+» on the connect screen changes nothing")
done()
