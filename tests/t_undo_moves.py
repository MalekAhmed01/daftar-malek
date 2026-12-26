# #94: every message that moves a task or adds one has «رجوع». #104 did the day buttons and the quick add (t_postpone.py); here are the others: the task window,
# a note made into a task, the team page, a course's lesson, a video's task, a project's steps, the assistant, the late-night day and a meeting its calendar refused.
# «رجوع» puts back only what that action changed, and says so when it could not. Both stores.
from harness import *

NORM = "o=>o&&Object.fromEntries(Object.entries(o).filter(([k,v])=>v!==null&&v!==''&&v!==false&&!(Array.isArray(v)&&!v.length)).sort())"
def row(pg, i, col="tasks"): return pg.evaluate("([c,i])=>(%s)((db.files[c]||{docs:{}}).docs[i])" % NORM, [col, i])   # as it is stored; empty is the same as not there
def has(pg, title): return pg.evaluate("s=>tasks.filter(t=>t.title===s).length", title)
def put(pg, i, col="tasks", **x):
    base = {} if col != "tasks" else {"title": "مهمة " + i, "area": "side", "kind": "", "pri": "blue", "client": "", "stage": "", "due": "", "notes": "", "status": "open", "planDate": "", "doneAt": None, "doneDate": None}
    pg.evaluate("([c,i,d])=>{for(const k in d)if(d[k]==='@today')d[k]=today();if(c==='tasks')d.createdAt=Date.now()-5*864e5;return db.collection(c).doc(i).set(d)}", [col, i, {**base, **x}])
    until(pg, "([...tasks,...notes,...videos]).some(x=>x.id==='%s')" % i)
def opened(pg): pg.evaluate("new Promise(r=>setTimeout(r,60))")   # the task window moves the cursor to its title just after it opens: words written before that go there
def said(pg): return pg.inner_text("#toast")
def quiet(pg): pg.evaluate("()=>{toastUndo=null;document.querySelector('#toast').hidden=true}")   # the message of the step before is not the one looked at
def undo(pg):
    if not until(pg, "!!document.querySelector('#toast:not([hidden]) .toast-undo')", 3000): return False
    pg.click("#toast .toast-undo"); pg.evaluate("new Promise(r=>setTimeout(r,60))"); return True   # both stores answer at once

def adds(pg):
    # the task window
    pg.tab("today"); quiet(pg); pg.evaluate("openEditor(null)"); pg.fill("#f-title", "من النافذة لليوم")
    pg.evaluate("()=>{const c=document.querySelector('#f-today');if(!c.checked)document.querySelector('#ed-today').click()}")
    pg.click("#editor button[type=submit]"); until(pg, "tasks.some(t=>t.title==='من النافذة لليوم')")
    ok("«اليوم»" in said(pg), "the task window says it went to today: " + said(pg))
    ok(undo(pg) and has(pg, "من النافذة لليوم") == 0, "…and its «رجوع» takes the new task away")
    quiet(pg); pg.evaluate("()=>{openEditor(null);document.querySelector('#f-area').value='study'}"); pg.fill("#f-title", "من النافذة بلا يوم")
    pg.evaluate("()=>{const c=document.querySelector('#f-today');if(c.checked)document.querySelector('#ed-today').click()}")
    pg.click("#editor button[type=submit]"); until(pg, "tasks.some(t=>t.title==='من النافذة بلا يوم')")
    ok("«" + pg.evaluate("AREA.study") + "»" in said(pg), "with no day it names the section: " + said(pg))
    ok(undo(pg) and has(pg, "من النافذة بلا يوم") == 0, "…and «رجوع» takes it away")
    # not saved: no «added», and the words stay
    quiet(pg); pg.evaluate("()=>{openEditor(null)}"); pg.fill("#f-title", "لم تُحفظ")
    pg.evaluate("()=>{window._c=col;col={doc:()=>({set:()=>Promise.reject(new Error('no'))})}}")
    pg.click("#editor button[type=submit]"); pg.wait_for_timeout(200); pg.evaluate("()=>{col=window._c}")
    ok("تمت الإضافة" not in said(pg) and pg.locator("#toast .toast-undo").count() == 0, "a task that was not saved is not called added: " + said(pg))
    ok(pg.is_visible("#overlay") and pg.input_value("#f-title") == "لم تُحفظ", "…and the window keeps its words"); pg.evaluate("closeEditor()")
    # a store that takes a moment, and a second press meanwhile
    quiet(pg); pg.evaluate("openEditor(null)"); pg.fill("#f-title", "مرة واحدة")
    pg.evaluate("()=>{window._c=col;col={doc:i=>({set:d=>new Promise(r=>setTimeout(()=>r(window._c.doc(i).set(d)),300))})};const f=document.querySelector('#editor');f.requestSubmit();f.requestSubmit()}")
    until(pg, "tasks.some(t=>t.title==='مرة واحدة')"); pg.wait_for_timeout(400); pg.evaluate("()=>{col=window._c}")
    ok(has(pg, "مرة واحدة") == 1 and not pg.is_visible("#overlay"), "two presses add one task: %d" % has(pg, "مرة واحدة"))
    # a note made into a task: the note comes back too
    for i, arch in (("n94a", False), ("n94b", True)):
        put(pg, i, "notes", text="ملاحظة " + i, d="@today", resolved=arch, resolvedAt=5 if arch else None, createdAt=1); was = row(pg, i, "notes")
        quiet(pg); pg.evaluate("i=>{const b=document.createElement('button');b.dataset.ntask=i;document.body.append(b);b.click();b.remove()}", i)
        pg.click("#editor button[type=submit]"); until(pg, "tasks.some(t=>t.noteId==='%s')" % i); until(pg, "notes.find(n=>n.id==='%s').taskId" % i)
        ok(undo(pg) and not pg.evaluate("i=>tasks.some(t=>t.noteId===i)", i), "a note made into a task: «رجوع» takes the task away")
        ok(row(pg, i, "notes") == was, "…and the note is as it was%s: %s" % (", in the archive" if arch else "", row(pg, i, "notes")))
    # the team page
    pg.evaluate("db.collection('config').doc('team').set({people:[{id:'p94',name:'سارة',sheet:''}]})"); until(pg, "team.length===1"); pg.tab("team"); quiet(pg)
    pg.fill('[data-tmadd="p94"] input', "فيديو للفريق"); pg.press('[data-tmadd="p94"] input', "Enter"); until(pg, "tasks.some(t=>t.title==='فيديو للفريق')")
    ok(pg.input_value('[data-tmadd="p94"] input') == "", "the box is empty for the next one"); pg.type('[data-tmadd="p94"] input', "التالي")
    ok("سارة" in said(pg) and undo(pg) and has(pg, "فيديو للفريق") == 0, "a task added for someone in the team: «رجوع» takes it away")
    ok(pg.input_value('[data-tmadd="p94"] input') == "التالي", "…and what is being typed next stays: " + pg.input_value('[data-tmadd="p94"] input'))

def lesson(pg):
    L = "tasks.find(t=>t.lessonOf==='c94')"
    put(pg, "c94", area="study", course={"chapters": [{"id": "h1", "t": "", "lessons": [{"id": "l1", "t": "الدرس الأول", "done": False, "doneDate": None}]}]})
    pg.evaluate("goView('project:c94')"); btn = '[data-lestoday="c94|h1|l1"]'; pg.wait_for_selector(btn)
    press = lambda: (quiet(pg), pg.locator(btn).first.click(), until(pg, "!document.querySelector('#toast').hidden"))
    press(); ok(undo(pg) and not pg.evaluate("!!" + L), "a lesson put in today: «رجوع» takes its new task away")
    ok(pg.locator(btn).first.get_attribute("aria-pressed") == "false", "…and its button says so")
    press(); quiet(pg); i = pg.evaluate(L + ".id"); was = row(pg, i)
    press(); ok(row(pg, i) != was and undo(pg) and row(pg, i) == was, "a lesson taken out of today: «رجوع» puts it back")
    pg.evaluate("i=>write(i,{status:'done',doneDate:plusDays(-2),doneAt:Date.now()-2*864e5,planDate:'',closeNote:'لاحقاً'})", i); was = row(pg, i)
    press(); ok(row(pg, i)["status"] == "open" and undo(pg) and row(pg, i) == was, "a finished lesson opened again for today: «رجوع» finishes it on its own day: %s" % row(pg, i))

def video(pg):
    put(pg, "v94", "videos", title="فيديو التجربة", status="idea", order=1, f={}, createdAt=1, updatedAt=1); pg.tab("content"); pg.wait_for_timeout(200)
    pg.click('.ct-card[data-vid="v94"]'); btn = '[data-cttoday="v94"]'; pg.wait_for_selector(btn); V = "tasks.find(t=>t.videoId==='v94')"
    pressed = lambda: pg.locator(btn).first.get_attribute("aria-pressed")
    press = lambda: (quiet(pg), pg.locator(btn).first.click(), until(pg, "!document.querySelector('#toast').hidden"))
    press(); ok(pressed() == "true" and undo(pg) and not pg.evaluate("!!" + V), "a video's task put in today: «رجوع» takes it away")
    ok(pressed() == "false", "…and the button on the video says so")
    press(); i = pg.evaluate(V + ".id"); was = row(pg, i)
    press(); ok(pressed() == "false" and undo(pg) and row(pg, i) == was and pressed() == "true", "taken out of today: «رجوع» puts it back")
    pg.evaluate("i=>write(i,{planDate:''})", i); was = row(pg, i); pg.evaluate("ctPaintDetail()")
    press(); ok(row(pg, i) != was and undo(pg) and row(pg, i) == was and pressed() == "false", "put in today again: «رجوع» takes the day off"); pg.evaluate("ctClose(false)")

def steps(pg):
    for p in ("pA", "pB"): put(pg, p, long=True, area="personal", kind="family")
    put(pg, "pB1", parentId="pB", area="personal", kind="family", notes="أول"); put(pg, "m94", area="personal", kind="health", client="عميل", notes="نص")
    # another project, chosen in the task window
    pg.tab("all"); was = row(pg, "m94"); quiet(pg); pg.evaluate("openEditor(tasks.find(t=>t.id==='m94'))"); pg.select_option("#f-proj", "pA"); until(pg, "tasks.find(t=>t.id==='m94').parentId==='pA'")
    opened(pg); pg.fill("#f-notes", "نص جديد"); until(pg, "tasks.find(t=>t.id==='m94').notes==='نص جديد'")
    pg.evaluate("()=>{document.querySelector('#toast').hidden=false}")   # the 5 seconds are not what is looked at
    ok(undo(pg) and row(pg, "m94") == {**was, "notes": "نص جديد"}, "put in a project: «رجوع» takes it out, with its client and kind, and what was typed since stays: %s" % row(pg, "m94"))
    ok(pg.evaluate("[document.querySelector('#f-proj').value,document.querySelector('#f-client').value,document.querySelector('#area-row').hidden]") == ["", "عميل", False], "…and the open window shows it")
    pg.evaluate("closeEditor()"); pg.wait_for_timeout(100); ok(row(pg, "m94") == {**was, "notes": "نص جديد"}, "…and closing the window changes nothing")
    # the last open step leaves its project, so the project closes: both come back
    put(pg, "pB2", parentId="pB", status="done", doneDate="@today", doneAt=5); a, b = row(pg, "pB1"), row(pg, "pB"); quiet(pg)
    pg.evaluate("openEditor(tasks.find(t=>t.id==='pB1'))"); pg.select_option("#f-proj", ""); until(pg, "tasks.find(t=>t.id==='pB').status==='done'")
    ok(undo(pg) and row(pg, "pB1") == a and row(pg, "pB") == b, "the last open step taken out: «رجوع» puts it back and opens the project: %s" % row(pg, "pB")); pg.evaluate("closeEditor()")
    # a step made into a main task by the button
    quiet(pg); pg.evaluate("openEditor(tasks.find(t=>t.id==='pB1'))"); pg.click("#ed-promote"); until(pg, "tasks.find(t=>t.id==='pB1').parentId===''")
    until(pg, "tasks.find(t=>t.id==='pB').status==='done'"); ok(undo(pg) and row(pg, "pB1") == a and row(pg, "pB") == b, "a step made into a main task: «رجوع» puts it back: %s" % row(pg, "pB1"))
    # what was typed a moment before the press goes with it, and what was typed after it stays
    quiet(pg); pg.evaluate("openEditor(tasks.find(t=>t.id==='pB1'))"); opened(pg); pg.fill("#f-notes", "كُتب قبلها"); pg.click("#ed-promote"); until(pg, "tasks.find(t=>t.id==='pB1').parentId===''")
    ok("كُتب قبلها" in row(pg, "pB1")["notes"], "the last words typed are in the main task: " + row(pg, "pB1")["notes"])
    pg.evaluate("write('pB1',{notes:'كُتب بعدها'})"); ok(undo(pg) and row(pg, "pB1") == {**a, "notes": "كُتب بعدها"}, "«رجوع» leaves a field that was changed again since: %s" % row(pg, "pB1"))
    pg.evaluate("write('pB1',{notes:'أول'})")
    # the window that asks about open steps
    put(pg, "pB3", parentId="pB"); c = row(pg, "pB3"); quiet(pg); pg.evaluate("openResolve('pB')")
    pg.click('[data-rsplit="pB1"]'); until(pg, "!document.querySelector('[data-rsplit=\"pB1\"]')")
    ok(undo(pg) and row(pg, "pB1") == a and pg.locator('[data-rsplit="pB1"]').count() == 1, "a step split from the window of open steps: «رجوع» puts it back, and the window lists it")
    quiet(pg); pg.click('[data-rsplit="pB1"]'); until(pg, "!document.querySelector('[data-rsplit=\"pB1\"]')"); pg.click('[data-rsplit="pB3"]'); until(pg, "tasks.find(t=>t.id==='pB').status==='done'")
    ok("بقى تاسك لوحده" in said(pg) and "مهمة pB" in said(pg), "the message says both: the step left, and the project closed: " + said(pg))
    ok(undo(pg) and row(pg, "pB3") == c and row(pg, "pB") == b, "the last one also closes the project: «رجوع» puts back the step and opens the project: %s" % row(pg, "pB")); pg.evaluate("closeResolve()")

def new_step(pg):
    # a step added to a finished main task opens it, and it was delivered to a client: from its row, and from the task window
    agreement(pg); put(pg, "s94", status="done", doneDate="@today", doneAt=5, area="work", client="عميل الاتفاق", deliveredOn="@today", closedAt=5); put(pg, "s95", parentId="s94", status="done", doneDate="@today", doneAt=5); was = row(pg, "s94")
    def by_row(): pg.evaluate("()=>{const f=document.createElement('form');f.dataset.addsub='s94';f.innerHTML='<input value=\"خطوة جديدة\">';document.body.append(f);f.requestSubmit();f.remove()}")
    def by_window(): pg.evaluate("()=>{openEditor(tasks.find(t=>t.id==='s94'));return edAddSub('خطوة جديدة')}")
    for how in (by_row, by_window):
        quiet(pg); how(); until(pg, "tasks.find(t=>t.id==='s94').status==='open'"); until(pg, "!document.querySelector('#toast').hidden")
        ok(row(pg, "s94").get("deliveredOn") is None and undo(pg) and has(pg, "خطوة جديدة") == 0 and row(pg, "s94") == was, "a step added to a finished task: «رجوع» takes it away and finishes the task again, with its delivery: %s" % row(pg, "s94"))
    pg.evaluate("closeEditor()")

def others(pg):
    # a task made from a note before 2026 goes back to the notes
    put(pg, "n94c", "notes", text="فكرة قديمة", d="@today", resolved=True, resolvedAt=7, createdAt=1); put(pg, "o94", noteId="n94c", planDate="@today", notes="تفاصيل"); a, n = row(pg, "o94"), row(pg, "n94c", "notes")
    pg.tab("today"); quiet(pg); pg.evaluate("()=>{const b=document.createElement('button');b.dataset.plan='o94';document.body.append(b);b.click();b.remove()}"); until(pg, "!tasks.some(t=>t.id==='o94')")
    ok(undo(pg) and row(pg, "o94") == a and row(pg, "n94c", "notes") == n, "back to the notes: «رجوع» brings the task and archives the note: %s" % row(pg, "o94"))
    # finished after midnight and counted on the day before
    put(pg, "night", status="done", doneDate="@today"); pg.evaluate("write('night',{doneAt:new Date(today()+'T01:00').getTime()})"); was = row(pg, "night"); pg.evaluate("render()"); quiet(pg)
    pg.evaluate("()=>{const d=document.createElement('div');d.innerHTML=nightFix(tasks.find(t=>t.id==='night'));document.body.append(d);d.firstChild.click();d.remove()}"); until(pg, "tasks.find(t=>t.id==='night').doneDate===plusDays(-1)")
    ok(undo(pg) and row(pg, "night") == was, "counted on the day before: «رجوع» counts it on its own: %s" % row(pg, "night"))

def agreement(pg):
    pg.evaluate("()=>{db.collection('clients').doc('k94').set({name:'عميل الاتفاق',createdAt:1});return db.collection('deals').doc('d94').set({clientId:'k94',count:4,start:plusDays(-9),createdAt:1})}"); until(pg, "dealsOf('عميل الاتفاق').length===1")

def assistant(pg):
    put(pg, "a1"); put(pg, "a2", planDate="@today"); put(pg, "a3", pri="black"); put(pg, "a4")
    # a finished task that was delivered to a client with an agreement: a new step opens it again
    agreement(pg)
    put(pg, "a5", status="done", doneDate="@today", doneAt=5, long=True, area="work", client="عميل الاتفاق", deliveredOn="@today", closedAt=5); put(pg, "a6", parentId="a5", status="done", doneDate="@today", doneAt=5)
    # a repeating task, and a lesson
    put(pg, "a7", planDate="@today", repeat={"days": [0, 1, 2, 3, 4, 5, 6]})
    put(pg, "c95", area="study", course={"chapters": [{"id": "h1", "t": "", "lessons": [{"id": "l1", "t": "الدرس", "done": False, "doneDate": None}]}]}); put(pg, "a8", lessonOf="c95", lesson="h1|l1")
    ids = ("a1", "a2", "a3", "a4", "a5", "a7", "a8", "c95"); was = [row(pg, i) for i in ids]; quiet(pg); notes = pg.evaluate("notes.length")
    pg.evaluate("""()=>{aiMsgs=[{role:'ai',text:'تمام',actions:[{type:'plan',id:'a1'},{type:'unplan',id:'a2'},{type:'pri',id:'a3',pri:'red'},{type:'done',id:'a4'},{type:'done',id:'a7'},{type:'done',id:'a8'},{type:'add',title:'من المساعد',area:'side',today:true},
      {type:'sub',parent:'a5',title:'خطوة من المساعد'},{type:'note',text:'ملاحظة من المساعد'}].map(x=>({...x,on:true}))}];return aiApply(0)}""")
    ok([row(pg, i) for i in ids] != was and has(pg, "من المساعد") == 1 and has(pg, "خطوة من المساعد") == 1 and pg.evaluate("notes.length") == notes + 1 and pg.evaluate("tasks.some(t=>t.repeatOf==='a7')"), "the assistant's changes are applied: " + said(pg))
    ok(undo(pg), "…and the message has «رجوع»"); until(pg, "!tasks.some(t=>/من المساعد/.test(t.title))")
    ok([row(pg, i) for i in ids] == was, "…which puts every task back: %s" % [(i, row(pg, i), w) for i, w in zip(ids, was) if row(pg, i) != w])
    ok(has(pg, "من المساعد") == 0 and has(pg, "خطوة من المساعد") == 0 and not pg.evaluate("tasks.some(t=>t.repeatOf==='a7')") and pg.evaluate("notes.length") == notes, "…and takes away what was added")
    ok(pg.evaluate("aiMsgs[0].actions.every(a=>!a.applied)"), "…so the list can be applied again")
    # a video's task made from a note: finishing it archives the note, and asks to move the video
    put(pg, "n94d", "notes", text="فكرة فيديو", d="@today", createdAt=1); put(pg, "v95", "videos", title="فيديو المساعد", status="idea", order=2, f={}, createdAt=1, updatedAt=1); put(pg, "a9", videoId="v95", videoStatus="idea", noteId="n94d", noteKind="task", planDate="@today")
    n, t = row(pg, "n94d", "notes"), row(pg, "a9"); quiet(pg); pg.evaluate("()=>{aiMsgs=[{role:'ai',text:'تمام',actions:[{type:'done',id:'a9',on:true}]}];return aiApply(0)}")
    b = pg.evaluate("['#toast','#ct-ask'].map(s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.top,r.bottom]})")
    ok(row(pg, "n94d", "notes")["resolved"] is True and pg.is_visible("#ct-ask") and b[0][1] <= b[1][0], "the question about the video does not cover the message: %s" % b)
    ok(undo(pg) and row(pg, "a9") == t and row(pg, "n94d", "notes") == n, "a finished task that came from a note: «رجوع» brings the note out of the archive too: %s" % row(pg, "n94d", "notes"))
    ok(not pg.is_visible("#ct-ask"), "…and the question goes away with it")

def meeting(pg):
    pg.context.route("https://script.google.com/**", lambda r: r.abort()); pg.tab("today")
    pg.evaluate("()=>{window.open=()=>{};calCfg={url:'https://script.google.com/macros/s/A/exec',key:'k'}}")
    quiet(pg); pg.fill("#qa-title", "اجتماع التجربة بكره الساعة 5"); pg.press("#qa-title", "Enter"); until(pg, "meetings.some(m=>m.title==='اجتماع التجربة')"); until(pg, "!calBusy", 15000)
    ok("ماتضافش" in said(pg) and "بكره 5:00" in said(pg) and undo(pg) and not pg.evaluate("meetings.some(m=>m.title==='اجتماع التجربة')"), "a meeting its calendar did not take: «رجوع» takes the meeting away")
    pg.context.unroute("https://script.google.com/**"); pg.context.route("https://script.google.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"err":"key"}', headers={"access-control-allow-origin": "*"}))
    quiet(pg); pg.fill("#qa-title", "اجتماع المفتاح بكره الساعة 5"); pg.press("#qa-title", "Enter"); until(pg, "meetings.some(m=>m.title==='اجتماع المفتاح')"); until(pg, "!calBusy", 15000)
    pg.set_viewport_size({"width": 390, "height": 844}); b = pg.evaluate("(()=>{const r=document.querySelector('#toast').getBoundingClientRect();return [r.left,r.right,r.height]})()"); pg.set_viewport_size({"width": 1100, "height": 900})
    ok(b[0] >= 8 and b[1] <= 382 and b[2] < 100, "on a phone a long message uses the width of the screen, not half of it: %s" % b)
    ok("تم تسجيل الاجتماع" in said(pg) and undo(pg) and not pg.evaluate("meetings.some(m=>m.title==='اجتماع المفتاح')"), "…also when the calendar's key is wrong, and the message says the meeting is there")
    pg.context.unroute("https://script.google.com/**"); pg.context.route("https://script.google.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":true,"id":"ev1"}', headers={"access-control-allow-origin": "*"}))
    quiet(pg); pg.fill("#qa-title", "اجتماع التقويم بكره الساعة 5"); pg.press("#qa-title", "Enter"); until(pg, "/اتضاف على الكالندر/.test(document.querySelector('#toast').textContent)", 15000)
    ok("بكره 5:00" in said(pg) and undo(pg) and not pg.evaluate("meetings.some(m=>m.title==='اجتماع التقويم')"), "in the calendar: the message says when, and «رجوع» takes it away"); pg.evaluate("()=>{calCfg=null}")

def refused(pg):
    # the undo itself could not be saved: it is said, and the task is still there
    pg.tab("today"); quiet(pg); pg.fill("#qa-title", "تبقى مكانها"); pg.press("#qa-title", "Enter"); until(pg, "tasks.some(t=>t.title==='تبقى مكانها')")
    pg.evaluate("()=>{window._c=col;col={doc:()=>({delete:()=>Promise.reject(new Error('no'))})}}"); undo(pg); pg.evaluate("()=>{col=window._c}")
    ok("تعذّر" in said(pg) and not pg.evaluate("document.querySelector('#toast').hidden") and has(pg, "تبقى مكانها") == 1, "an undo that could not be saved says so: " + said(pg))
    ok(undo(pg) and has(pg, "تبقى مكانها") == 0, "…and can be pressed again")
    # the same for a day, and for other fields
    put(pg, "r94", planDate="@today"); put(pg, "rP", long=True)
    for what, do in (("a day", "setDay('r94',plusDays(3))"), ("a project", "(()=>{openEditor(tasks.find(t=>t.id==='r94'));const p=document.querySelector('#f-proj');p.value='rP';p.dispatchEvent(new Event('change',{bubbles:true}))})()")):
        was = row(pg, "r94"); quiet(pg); pg.evaluate(do); until(pg, "!document.querySelector('#toast').hidden&&toastUndo")
        pg.evaluate("()=>{window._c=col;col={doc:()=>({update:()=>Promise.reject(new Error('no'))})}}"); undo(pg); pg.evaluate("()=>{col=window._c}")
        ok("تعذّر" in said(pg) and row(pg, "r94") != was and undo(pg) and row(pg, "r94") == was, "an undo of %s that could not be saved says so, and works when pressed again: %s" % (what, said(pg)))
    pg.evaluate("closeEditor()")

def log(pg):
    # the event log: taking back a change of project says nothing about the day
    put(pg, "pC", long=True); put(pg, "e94", planDate="@today"); quiet(pg); pg.evaluate("openEditor(tasks.find(t=>t.id==='e94'))"); pg.select_option("#f-proj", "pC"); until(pg, "tasks.find(t=>t.id==='e94').parentId==='pC'"); ok(undo(pg), "setup: a change of project taken back"); pg.evaluate("closeEditor()")
    e = pg.evaluate("Object.values(db.files).filter(f=>f.name.startsWith('events-')).flatMap(f=>Object.values(f.docs)).filter(e=>e.task==='e94'&&e.type==='undone')")
    ok(len(e) == 1 and all(x["from"] == x["to"] for x in e), "the log does not say the day changed: %s" % [(x["from"], x["to"]) for x in e])

import sys
for build in (None, SB_BUILD):
    print("==", build or "GitHub")
    with (page(1100, 900, build=build) if build else page(1100, 900)) as pg:
        pg.set_default_timeout(5000); pg.wait_for_timeout(300); pg.evaluate("try{dsClose()}catch(e){}")
        for part in (adds, lesson, video, steps, new_step, others, assistant, meeting, refused, log):
            if len(sys.argv) > 1 and part.__name__ not in sys.argv[1:]: continue
            try: part(pg)
            except Exception as e: ok(False, part.__name__ + " stopped: " + str(e).split("\n")[0])
        stored = lambda: pg.gh.load_json("tasks")
        for _ in range(40):
            if not pg.evaluate("db.busy()"): break
            pg.wait_for_timeout(250)
        ok(not [1 for t in stored().values() if t.get("title") in ("من النافذة لليوم", "من النافذة بلا يوم", "فيديو للفريق", "من المساعد")], "what was taken back is not in the store either")
        if len(sys.argv) < 2:
            m, o, n = stored().get("m94", {}), stored().get("o94", {}), pg.gh.load_json("notes").get("n94a", {})
            ok(m.get("client") == "عميل" and not m.get("parentId") and o.get("notes") == "تفاصيل" and n.get("text") and not n.get("resolved"), "…and what was put back is there: %s" % [m.get("client"), m.get("parentId"), o.get("notes"), n.get("resolved")])
done()
