# #16: the notebook by keyboard and screen reader: messages are said, a task opens with Enter, the cursor is never lost, and a window keeps it.
from harness import *
from playwright.sync_api import Browser
ON = "document.activeElement===document.body"
AT = "(()=>{const a=document.activeElement;return a.id||Object.keys(a.dataset).join()||a.className||a.tagName})()"
IN = "s=>!!document.activeElement.closest(s)"
def stays(pg, box, n=30):
    """how many of n presses of Tab, and then of Shift+Tab, leave the box"""
    out = 0
    for key in ("Tab", "Shift+Tab"):
        for _ in range(n):
            pg.keyboard.press(key); out += 0 if pg.evaluate(IN, box) else 1
    return out
CHK = "#view .task > [data-toggle]"

with page(1280, 900) as pg:
    pg.tab("today")
    # said aloud
    ok(pg.evaluate("(()=>{const e=$('#toast-say');return !!e&&e.getAttribute('role')==='status'&&!e.hidden&&!e.closest('[hidden]')})()"), "a place for messages is in the page from the start")
    pg.evaluate("toast('تم الحفظ')"); ok(until(pg, "$('#toast-say').textContent==='تم الحفظ'"), "a message is said")
    pg.evaluate("window._n=0;new MutationObserver(()=>_n++).observe($('#toast-say'),{childList:true,characterData:true,subtree:true});toast('تم الحفظ')")
    ok(until(pg, "_n>0&&$('#toast-say').textContent==='تم الحفظ'"), "the same message again is said again")
    bad = pg.evaluate("[...document.querySelectorAll('#view [data-toggle]')].filter(b=>{const t=tasks.find(x=>x.id===b.dataset.toggle);return !(b.getAttribute('aria-label')||b.textContent).includes(t.title)}).length")
    ok(bad == 0, f"every tick button names its task ({bad} do not)")
    # a task by keyboard
    title = "#view .task .title[role=button]"
    ok(pg.locator(title).count() == pg.locator("#view .task").count() > 1, "every title can be reached")
    ok(pg.evaluate("[...document.querySelectorAll('#view .task .title')].every(t=>t.dir==='auto'&&getComputedStyle(t).textAlign==='right')"), "a title follows its own language and stays on the right")
    for key in ("Enter", "Space"):
        pg.focus(title); pg.keyboard.press(key); pg.wait_for_timeout(250)
        ok(not pg.evaluate("$('#overlay').hidden") and pg.evaluate(IN, "#editor"), f"{key} opens it, with the cursor in its window: " + pg.evaluate(AT))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
        ok(pg.evaluate("document.activeElement.matches('#view .task .title')"), f"Escape gives the cursor back to the title: " + pg.evaluate(AT))
    # a change was saved and the list drawn again while the window was open
    first = pg.evaluate("document.querySelector('#view .task').querySelector('[data-edit]').dataset.edit")
    pg.focus(title); pg.keyboard.press("Enter"); pg.wait_for_timeout(250); pg.fill("#f-notes", "سطر جديد")
    until(pg, f"tasks.find(t=>t.id==='{first}').notes==='سطر جديد'"); pg.wait_for_timeout(300); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    ok(pg.evaluate("(document.activeElement.closest('[data-edit]')||{dataset:{}}).dataset.edit") == first, "after an edit too: " + pg.evaluate(AT))
    # a button that changes its own state stays under the cursor, and never becomes the tick
    plan = "#view .task :is([data-plan],[data-tomorrow])"
    pg.tab("all"); pg.focus(plan); tid = pg.evaluate("document.activeElement.dataset.plan||document.activeElement.dataset.tomorrow"); pg.keyboard.press("Enter"); pg.wait_for_timeout(500)
    ok(pg.evaluate("document.activeElement.dataset.plan||document.activeElement.dataset.tomorrow") == tid, "«today» pressed: the cursor stays on it: " + pg.evaluate(AT))
    pg.evaluate("folded.delete('t:done')"); pg.tab("today")
    # ticking and deleting
    n = pg.locator(CHK).count(); ids = pg.evaluate(f"[...document.querySelectorAll('{CHK}')].map(b=>b.dataset.toggle)")
    pg.keyboard.press("Tab"); pg.focus(f'[data-toggle="{ids[0]}"]'); pg.keyboard.press("Enter")
    until(pg, f"tasks.find(t=>t.id==='{ids[0]}').status==='done'"); pg.wait_for_timeout(1200)
    ok(pg.evaluate("document.activeElement.matches('#view [data-toggle]')"), "after a tick the cursor is on a tick button: " + pg.evaluate(AT))
    ok(pg.evaluate("!document.activeElement.closest('.is-done')&&document.activeElement.dataset.toggle") != ids[0] and not pg.evaluate("!!document.activeElement.closest('.is-done')"), "of the next task, not of the finished one")
    # a finished task opened again: the cursor does not land on an open task's tick, where Enter would finish that one
    fin = "#view .task.is-done > [data-toggle]"
    pg.focus(fin); d = pg.evaluate("document.activeElement.dataset.toggle"); pg.keyboard.press("Enter"); until(pg, f"tasks.find(t=>t.id==='{d}').status!=='done'"); pg.wait_for_timeout(700)
    ok(pg.evaluate("!document.activeElement.dataset.toggle||!!document.activeElement.closest('.is-done')") and not pg.evaluate(ON), "after opening one again: " + pg.evaluate(AT))
    m = pg.locator("#view .task .row-more").last; m.focus(); pg.keyboard.press("Enter"); pg.wait_for_selector(".pop")
    ok(stays(pg, ".pop", 8) == 0 and pg.locator(".pop").count() == 1, "Tab stays in a menu")
    pg.locator(".pop button:has-text('امسح')").focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(300)
    if pg.locator(".pop button:has-text('امسح')").count(): pg.locator(".pop button:has-text('امسح')").focus(); pg.keyboard.press("Enter")
    ok(until(pg, "$('#toast').textContent.includes('اتمسح')"), "deleted"); pg.wait_for_timeout(400)
    ok(not pg.evaluate(ON), "after deleting, the cursor is not lost: " + pg.evaluate(AT))
    # with a mouse nothing jumps
    pg.tab("all"); pg.click(CHK + " >> nth=1"); pg.wait_for_timeout(1200); ok(pg.evaluate("!document.activeElement.matches(':focus-visible')"), "a click with a mouse draws no ring anywhere")

for w in (1280, 390):
    with page(w, 844) as pg:
        pg.tab("today")
        pg.evaluate("document.querySelector('#view [data-toggle]').focus();openSearch()"); pg.wait_for_timeout(200)
        ok(stays(pg, "#search-ov") == 0, f"{w}: Tab stays in the search"); pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
        ok(pg.evaluate("$('#search-ov').hidden") and not pg.evaluate(ON), f"{w}: Escape closes it and the cursor is back")
        pg.focus("#ai-fab"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
        ok(pg.evaluate(IN, "#ai-ov") and stays(pg, "#ai-ov") == 0, f"{w}: Tab stays in the assistant")
        seen = 0
        for _ in range(12): pg.keyboard.press("Tab"); seen += pg.evaluate("document.activeElement.hasAttribute('data-aiclose')")
        ok(seen > 0, f"{w}: its close button can be reached")
        pg.evaluate("document.querySelector('#view [data-toggle]').focus()"); pg.keyboard.press("Tab"); ok(not pg.evaluate(IN, "#ai-ov"), f"{w}: beside it the page is still used with Tab")
        pg.focus("#ai-ov [data-aiclose]")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200); ok(pg.evaluate("$('#ai-ov').hidden") and pg.evaluate(AT) == "ai-fab", f"{w}: closed: the cursor is on its button: " + pg.evaluate(AT))
        pg.keyboard.press("Enter"); pg.wait_for_timeout(200); pg.click("[data-aiclose]"); pg.wait_for_timeout(200); ok(pg.evaluate(AT) == "ai-fab", f"{w}: also with the close button: " + pg.evaluate(AT))
        pg.evaluate("openEditor(tasks.find(t=>t.status!=='done'&&!t.parentId&&!t.repeatOf))"); pg.wait_for_timeout(200); pg.evaluate("$('#ed-ai').focus();$('#ed-ai').click()"); pg.wait_for_timeout(250); pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
        ok(not pg.evaluate(ON), f"{w}: opened from a task, the cursor is not lost: " + pg.evaluate(AT))
        if w == 390:
            b = pg.locator("#tabs button").last; b.focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(350)
            ok(pg.evaluate("document.body.classList.contains('side-open')") and stays(pg, "#side", 40) == 0, "Tab stays in the «more» list")
            pg.keyboard.press("Escape"); pg.wait_for_timeout(350); ok(not pg.evaluate("document.body.classList.contains('side-open')") and pg.evaluate("document.activeElement===[...document.querySelectorAll('#tabs button')].pop()"), "Escape closes it and the cursor is back on «more»: " + pg.evaluate(AT))
            pg.focus("#hd-more"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200); ok(stays(pg, "#hd-menu", 8) == 0, "Tab stays in the menu of the header")
            pg.keyboard.press("Escape"); ok(pg.evaluate(AT) == "hd-more", "and Escape gives the cursor back")

with page(1280, 900, build=SB_BUILD) as pg:
    for open_, box in (("btAccount()", "#bt-acc"), ("btFeedback()", "#bt-fb")):
        pg.focus("#qa-title"); pg.evaluate(open_); pg.wait_for_timeout(250)
        ok(pg.evaluate(IN, box) and stays(pg, box, 12) == 0, box + ": takes the cursor and keeps it")
        if box == "#bt-fb": pg.fill("#bt-msg", "رأي لم يُرسل"); pg.focus("#bt-msg")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
        ok(pg.locator(box).count() == 0 and pg.evaluate(AT) == "qa-title", box + ": Escape closes it and the cursor is back: " + pg.evaluate(AT))
    pg.evaluate("btFeedback()"); ok(pg.input_value("#bt-msg") == "رأي لم يُرسل", "words not sent are still there when it is opened again")

# fingers
_new = Browser.new_context
Browser.new_context = lambda self, **k: _new(self, **{**k, "has_touch": True, "is_mobile": True})
HIT = """s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect(),p=getComputedStyle(e,'::after');
  const on=p.content!=='none'&&p.position==='absolute',v=k=>on?Math.max(0,-parseFloat(p[k])||0):0;return [Math.round(r.width+v('left')+v('right')),Math.round(r.height+v('top')+v('bottom'))]})"""
with page(390, 844) as pg:
    pid = pg.evaluate("tasks.find(t=>subsOf(t.id).some(s=>s.status!=='done')).id")
    for view, sels in (("today", [".tag.parent-of[data-crumb]"]), ("all", [".pj-link"]), ("project:" + pid, [".pj-wbtn"]), ("focus", ["[data-sesdel]"])):
        pg.evaluate("v=>goView(v)", view); pg.wait_for_timeout(200)
        for s in sels:
            got = pg.evaluate(HIT, "#view " + s); ok(got and all(h >= 44 and w >= 44 for w, h in got), f"{view} {s}: at least 44 by 44 {got[:3]}")
    # what a finger really hits: the whole title is the title's
    for view in ("today", "all", "project:" + pid):
        pg.evaluate("v=>goView(v)", view); pg.wait_for_timeout(200)
        wrong = pg.evaluate("""()=>{const bad=[];for(const t of document.querySelectorAll('#view .task .title')){t.scrollIntoView({block:'center'});const r=t.getBoundingClientRect();
          for(const y of [r.top+2,r.top+r.height/2,r.bottom-2])for(const x of [r.right-6,r.left+r.width/2,r.left+6]){const e=document.elementFromPoint(x,y);if(e&&e.closest('.task')&&e.closest('.meta'))bad.push(t.textContent+' '+Math.round(r.bottom-y))}}return bad}""")
        ok(wrong == [], f"{view}: a small button does not cover a title {wrong[:3]}")
    pg.evaluate("openEditor(tasks.find(t=>subsOf(t.id).length))"); pg.wait_for_timeout(200)
    for s in ("#ed-due-b", "#ed-today", "#ed-subin", "#ed-delete", "#f-title", "#f-notes"):
        got = pg.evaluate(HIT, s); ok((got or s == "#ed-delete") and all(h >= 44 for w, h in got), f"task window {s}: at least 44 high {got}")
    pg.evaluate("closeEditor(true);openEditor(tasks.find(t=>t.status!=='done'&&!t.parentId&&!t.repeat&&!t.repeatOf&&!t.course&&!t.book&&!subsOf(t.id).length))"); pg.wait_for_timeout(200)
    got = pg.evaluate(HIT, "#ed-rep-add"); ok(got and all(h >= 44 for w, h in got), f"task window, repeat: at least 44 high {got}")
done()
