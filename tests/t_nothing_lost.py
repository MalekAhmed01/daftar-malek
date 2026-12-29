# #14: what the audit of the last-moment saves, the library, the calendar and the trash still found.
import json
from harness import *
FS = open(S + "/fsmock.js").read()
HIDE = "()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.visibilityState}"
STORES = ("stage_full.html", SB_BUILD)
said = lambda pg: pg.inner_text("#toast")

# a file of the Obsidian folder, changed in Obsidian while it is open here
with page(1280, 900, init=FS) as pg:
    home = "window.__vault.c['Home.md']"
    pg.tab("files"); pg.click("[data-vpick]"); pg.wait_for_selector(".vrow")
    pg.evaluate("fOpenVault('Home.md')"); until(pg, "fOpen&&fOpen.src==='vault'")
    pg.click("[data-fedit]"); pg.fill("#fv-text", "تعديل هنا")
    pg.evaluate(home + ".text='تعديل من أوبسيديان'"); pg.click("[data-fsave]"); until(pg, "!fSaving")
    ok(pg.evaluate(home + ".text") == "تعديل من أوبسيديان", "the newer text of the folder is not written over")
    ok("تم تعديل الملف" in said(pg) and pg.input_value("#fv-text") == "تعديل هنا", "it says so, and what was typed stays: " + said(pg))
    pg.click("[data-fsave]"); until(pg, "!fSaving")
    ok(pg.evaluate(home + ".text") == "تعديل من أوبسيديان", "pressing save again does not write over it either")
    pg.click("[data-fcancel]"); ok("تعديل من أوبسيديان" in pg.inner_text(".rd-md"), "cancel shows the new text")
    for t in ("الأول", "الثاني"):
        pg.click("[data-fedit]"); pg.fill("#fv-text", t); pg.click("[data-fsave]"); until(pg, "!fSaving&&!fEdit")
        ok(pg.evaluate(home + ".text") == t, "and saving works again: " + t)

# a library file being edited when the phone drops the page
def draft(build):
    with page(400, 850, build=build) as pg:
        opened = "fOpen&&!fOpen.loading"
        def open_():
            pg.tab("files"); pg.wait_for_selector("[data-fopen]"); pg.click("[data-fopen]"); until(pg, opened)
        def dropped():
            pg.evaluate(HIDE); pg.evaluate("fDirty=false"); pg.reload(); pg.wait_for_timeout(1000)
        pg.tab("files"); pg.set_input_files("#f-up2", {"name": "a.md", "mimeType": "text/markdown", "buffer": "أصل".encode()})
        until(pg, "lib.length===1&&!fBusy"); pg.wait_for_timeout(1200)
        open_(); pg.click("[data-fedit]"); pg.fill("#fv-text", "كلام لم يُحفظ"); dropped(); open_()
        ok(until(pg, "($('#fv-text')||{}).value==='كلام لم يُحفظ'"), build + ": the draft comes back with its file")
        pg.click("[data-fsave]"); until(pg, "!fSaving&&!fEdit"); pg.wait_for_timeout(800)
        pg.evaluate("fClose();render()"); open_()
        ok(pg.evaluate("fOpen.text==='كلام لم يُحفظ'&&!fEdit"), build + ": saved, and the kept copy is gone")
        # typed back to what is stored: the copy kept before that is no draft any more
        pg.click("[data-fedit]"); pg.fill("#fv-text", "تراجعت عنه"); pg.evaluate(HIDE); pg.fill("#fv-text", "كلام لم يُحفظ"); pg.evaluate(HIDE)
        ok(not pg.evaluate("Object.values(localStorage).some(v=>v.includes('تراجعت عنه'))"), build + ": an undone draft does not come back")
        pg.click("[data-fcancel]")
        # cancel removes the draft
        pg.click("[data-fedit]"); pg.fill("#fv-text", "تعديل ألغيته"); pg.evaluate(HIDE); pg.click("[data-fcancel]")
        ok(not pg.evaluate("Object.values(localStorage).some(v=>v.includes('تعديل ألغيته'))"), build + ": cancel removes it")
        # the file changed after the draft: the draft is shown, and it cannot replace the newer text
        pg.click("[data-fedit]"); pg.fill("#fv-text", "مسودة قديمة"); pg.evaluate(HIDE)
        pg.evaluate("()=>{const k=Object.keys(localStorage).find(k=>k.includes('file-draft')),d=JSON.parse(localStorage.getItem(k));Object.values(d.files)[0].ver='x|y';localStorage.setItem(k,JSON.stringify(d));fDirty=fEdit=false}")
        pg.reload(); pg.wait_for_timeout(1000); open_(); until(pg, "fEdit")
        pg.click("[data-fsave]"); until(pg, "!fSaving")
        ok("تم تعديل الملف" in said(pg) and pg.input_value("#fv-text") == "مسودة قديمة", build + ": an older draft is shown but not saved over the newer file: " + said(pg))
        pg.click("[data-fcancel]"); ok("كلام لم يُحفظ" in pg.inner_text(".rd-md"), build + ": cancel shows the stored text")
        # signing out leaves nothing behind
        pg.click("[data-fedit]"); pg.fill("#fv-text", "سر الملف"); pg.evaluate(HIDE); pg.evaluate("()=>{jForget()}")
        ok(not pg.evaluate("Object.values(localStorage).some(v=>v.includes('سر الملف'))"), build + ": signing out removes it")
        pg.evaluate("fDirty=false")

# the task window. It moves the cursor to the title 30 ms after it opens: what is typed before that lands there
def open_(pg, id):
    pg.evaluate("id=>openEditor(tasks.find(t=>t.id===id))", id); pg.wait_for_timeout(150)
def window_(build):
    with page(1000, 800, build=build) as pg:
        pg.evaluate("(async()=>{for(const i of ['e1','e2'])await write(i,{title:i,area:'work',status:'open',pri:'blue',createdAt:1},true)})()")
        until(pg, "tasks.some(t=>t.id==='e2')")
        open_(pg, "e1"); pg.fill("#ed-subin", "خطوة بلا إنتر"); pg.click("#ed-close")
        ok(until(pg, "tasks.filter(t=>t.parentId==='e1'&&t.title==='خطوة بلا إنتر').length===1"), build + ": a sub-step typed without Enter is added on closing")
        open_(pg, "e1"); pg.fill("#ed-subin", "خطوة ثم ملاحظة"); pg.fill("#f-notes", "ملاحظة")
        until(pg, "tasks.find(t=>t.id==='e1').notes==='ملاحظة'"); pg.wait_for_timeout(200)
        ok(pg.input_value("#ed-subin") == "خطوة ثم ملاحظة", build + ": the sub-step's box keeps its words when the task is saved and drawn again")
        pg.press("#f-client", "Enter"); pg.wait_for_timeout(300); open_(pg, "e2")
        ok(until(pg, "tasks.filter(t=>t.parentId==='e1'&&t.title==='خطوة ثم ملاحظة').length===1") and pg.input_value("#ed-subin") == "", build + ": added once to its own task, also when Enter in another field closed the window")
        pg.fill("#f-notes", "آخر كلمة"); pg.click("#ed-delete"); pg.click("#ed-close")
        ok(until(pg, "tasks.find(t=>t.id==='e2').notes==='آخر كلمة'"), build + ": pressing delete once and leaving keeps the last words")
        open_(pg, "e2"); pg.click("#ed-delete"); pg.fill("#f-notes", "بعد أول ضغطة"); pg.click("#ed-delete")
        ok(until(pg, "!tasks.some(t=>t.id==='e2')&&trash.some(x=>x.oid==='e2')"), build + ": deleted")
        ok(pg.evaluate("trash.find(x=>x.oid==='e2').data.notes") == "بعد أول ضغطة", build + ": the copy in the bin has the last words")
        pg.wait_for_timeout(300); ok(not pg.evaluate("tasks.some(t=>t.id==='e2')"), build + ": and the task does not come back")
        # restoring a task that is back already, and was changed since
        pg.evaluate("(async()=>{await col.doc('e2').set({title:'أحدث',area:'work',status:'open',createdAt:1});await restoreTrash(trash.find(x=>x.oid==='e2').id)})()")
        pg.wait_for_timeout(600); ok(pg.evaluate("tasks.find(t=>t.id==='e2').title") == "أحدث", build + ": restoring does not replace a newer copy")
        # a section's name in the settings, still in its box
        pg.tab("settings"); pg.wait_for_selector("[data-srt]"); pg.click("[data-srtadd]"); pg.focus("[data-srt] >> nth=0"); pg.fill("[data-srt] >> nth=0", "روتين جديد"); pg.evaluate(HIDE)
        ok(until(pg, "routineItems.some(i=>i.t==='روتين جديد')"), build + ": a name in the settings is saved when the page goes away")
        n = pg.evaluate("routineItems.length"); pg.focus("[data-srt] >> nth=0"); pg.keyboard.press("Control+a"); pg.keyboard.press("Backspace")   # fill() would also leave the box
        pg.evaluate(HIDE); pg.wait_for_timeout(500)
        ok(pg.evaluate("routineItems.length") == n and pg.evaluate("routineItems[0].t") == "روتين جديد", build + ": a name that was only cleared is not deleted")
        pg.fill("[data-srt] >> nth=0", "روتين جديد")

# the calendar: a delete or an edit that did not arrive is sent again; the meeting's id goes with every request
def calendar(build):
    down, got = [True], []
    def apps(route):
        d = json.loads(route.request.post_data or "{}"); h = {"access-control-allow-origin": "*"}
        if down[0]: return route.abort()
        got.append(d); route.fulfill(status=200, body=json.dumps({"ok": True, "id": d.get("id") or "new"}), headers=h)
    with page(1000, 800, build=build) as pg:
        pg.context.route("https://script.google.com/**", apps)
        pg.evaluate("(async()=>{calCfg={url:'https://script.google.com/macros/s/A/exec',key:'k'};for(const i of ['m1','m2'])await meetCol.doc(i).set({title:i,date:nextDay(today()),time:'17:00',calId:'ev-'+i,createdAt:1})})()")
        until(pg, "meetings.length===2"); pg.evaluate("goView('today')")
        pg.click('[data-meetdel="m1"]'); pg.click('[data-meetdel="m1"]')
        ok(until(pg, "document.querySelector('#toast').innerText.includes('التقويم')"), build + ": it says that the event is still in the calendar: " + said(pg))
        pg.evaluate("(async()=>{await meetCol.doc('m2').update({title:'جديد'});calSave('m2')})()"); pg.wait_for_timeout(500)
        quiet = "document.querySelector('#toast').textContent=''"; pg.evaluate(quiet); pg.evaluate("calRetry()"); pg.wait_for_timeout(600)
        ok(pg.evaluate("document.querySelector('#toast').textContent") == "", build + ": trying again by itself says nothing when it fails")
        down[0] = False; pg.evaluate("calRetry()"); pg.wait_for_timeout(1000)
        dels = [d for d in got if d["action"] == "delete"]; saves = [d for d in got if d["action"] == "save"]
        ok([(d["id"], d["mid"]) for d in dels] == [("ev-m1", "m1")], build + ": the delete is sent again: " + str(dels))
        ok([(d["id"], d["mid"], d["title"]) for d in saves] == [("ev-m2", "m2", "جديد")], build + ": and the edit: " + str(saves))
        got.clear(); pg.evaluate("calRetry()"); pg.wait_for_timeout(400); ok(got == [], build + ": once only")
        # a meeting that is there again keeps its event
        pg.evaluate("(async()=>{crKeep('del:m2','ev-m2');await calRetry()})()"); pg.wait_for_timeout(600)
        ok(got == [] and pg.evaluate("Object.keys(keptRead(CR_KEY)).length") == 0, build + ": a kept delete of a meeting that came back is dropped: " + str(got))
        pg.evaluate("(async()=>{db.current=async()=>false;crKeep('edit:m2','ev-m2');await calRetry()})()"); pg.wait_for_timeout(400)
        ok(got == [], build + ": nothing is sent from a list that may be old")

calendar(STORES[0])
for b in STORES: window_(b)
for b in STORES: draft(b)
calendar(STORES[1])
done()
