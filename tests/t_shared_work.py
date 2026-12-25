# One shared client (#115, 42_shared_client.js): its videos and tasks, for two people in two browsers on the real schema (shared_world.py).
from shared_world import *
import datetime
DAY = lambda n: (testclock.today() + datetime.timedelta(days=n)).isoformat()

class Client(World):
    def __init__(self, p, name="عميل أول"):
        super().__init__(p); self.c = self.client(name)
        self.ids = {m["name"]: m["id"] for m in self.db.rpc(self.nour, "project_state", p_project=self.c)["members"]}
    def items(self): return {i["title"]: i for i in self.db.rpc(self.nour, "project_state", p_project=self.c)["items"]}
    def add(self, title, who=("نور",), kind="video", due=None, by=None):
        i = new(); self.db.rpc(by or self.nour, "project_item_save", p_project=self.c, p_id=i, p_kind=kind, p_title=title, p_assignees=[self.ids[x] for x in who], p_due=due); return i
    def at(self, who, **k): pg = self.open(who, "#/shared/" + self.c, **k); sees(pg, "الفيديوهات"); return pg
row = lambda pg, t: pg.locator(".sh-items li", has_text=t)
heading = lambda pg, t: until(pg, "t=>[...document.querySelectorAll('#sh h2')].some(h=>h.innerText.includes(t))", t)

def whole_way(p):
    w = Client(p); nour = w.open("nour", notebook=True); sees(nour, "عميل أول"); nour.locator(".sh-list .sh-open").click()
    ok(heading(nour, "عميل أول") and nour.evaluate("location.hash") == "#/shared/" + w.c, "a client opens, with an address of its own")
    nour.fill("#sh-new-video", "فيديو تعريفي"); nour.keyboard.press("Enter")
    ok(sees(nour, "فيديو تعريفي") and until(nour, "document.querySelector('#sh-new-video').value===''"), "a new video is on the page and its line is empty"); i = w.items()["فيديو تعريفي"]
    ok((i["assignees"], i["due_on"], i["stage"], i["kind"]) == ([w.ids["نور"]], None, "todo", "video"), "it is on whoever added it")
    tarek = w.at("tarek"); ok(sees(tarek, "فيديو تعريفي") and "على نور" in row(tarek, "فيديو تعريفي").inner_text() and row(tarek, "فيديو تعريفي").locator("button,select").count() == 0, "the partner sees whose it is, and nothing to press on it")
    row(nour, "فيديو تعريفي").locator("select").select_option("draft"); ok(until(tarek, "document.querySelector('.sh-stage')?.innerText==='مسودة'"), "a new stage shows at the partner without a reload"); ok(w.items()["فيديو تعريفي"]["stage"] == "draft", "and is stored")
    btn(nour, "تم التسليم").click(); ok(sees(tarek, "المكتمل 1") and sees(nour, "المكتمل 1") and sees(nour, "المفتوح 0"), "delivered: both counts move")
    i = w.items()["فيديو تعريفي"]; ok((i["stage"], i["done_by"], i["done_on"]) == ("delivered", w.ids["نور"], DAY(0)), "with who and when")
    btn(tarek, "المكتمل 1").click(); ok(sees(tarek, "تم تسليمه") and "نور" in row(tarek, "فيديو تعريفي").inner_text() and row(tarek, "فيديو تعريفي").get_by_role("button").count() == 0, "the partner reads who delivered it")
    btn(nour, "المكتمل 1").click(); btn(nour, "تراجع").click(); ok(sees(nour, "المكتمل 0") and sees(tarek, "المكتمل 0") and w.items()["فيديو تعريفي"]["done_on"] is None, "and taking it back moves both again")
    # editing: name, owner, date
    btn(tarek, "المفتوح 1").click(); btn(nour, "المفتوح 1").click(); row(nour, "فيديو تعريفي").locator(".sh-open").click(); nour.fill("#sh-it", "فيديو الافتتاح"); nour.select_option("#sh-iw", label="طارق"); nour.evaluate("d=>{const e=document.querySelector('#sh-id');e.value=d}", DAY(3)); btn(nour, "حفظ").click()
    ok(sees(tarek, "فيديو الافتتاح") and sees(nour, "على طارق"), "a new title and owner, at both"); i = w.items()["فيديو الافتتاح"]; ok((i["assignees"], i["due_on"]) == ([w.ids["طارق"]], DAY(3)), "stored with its date")
    ok(row(nour, "فيديو الافتتاح").locator("button,select").count() == 0, "it is his now, so she only reads it")
    # a task for both of them, finished by one
    tarek.fill("#sh-new-task", "مراجعة مشتركة"); tarek.keyboard.press("Enter"); sees(tarek, "مراجعة مشتركة"); row(tarek, "مراجعة مشتركة").locator(".sh-open").click(); tarek.select_option("#sh-iw", value="all"); btn(tarek, "حفظ").click()
    ok(sees(nour, "على نور وطارق"), "a task on both"); row(nour, "مراجعة مشتركة").get_by_role("button", name="تمت", exact=True).click(); ok(sees(tarek, "المكتمل 1"), "one of them finishes it for both"); btn(tarek, "المكتمل 1").click(); ok("نور" in row(tarek, "مراجعة مشتركة").inner_text(), "and he sees who did")
    # delete, and undo
    btn(tarek, "المفتوح 1").click(); row(tarek, "فيديو الافتتاح").locator(".sh-open").click(); btn(tarek, "حذف").click(); btn(tarek, "تأكيد الحذف").click(); ok(gone(nour, "فيديو الافتتاح"), "deleted for both")
    tarek.locator("#toast button").click(); ok(sees(nour, "فيديو الافتتاح"), "and brought back with the toast's undo")
    btn(nour, "‹ كل العملاء").click(); ok(sees(nour, "عمل واحد مفتوح") and "التالي: فيديو الافتتاح" in nour.inner_text("#view") and nour.evaluate("location.hash") == "#/shared", "the list says how much is open and what is next")
    nour.go_back(); ok(heading(nour, "عميل أول"), "Back opens the client again"); nour.go_forward(); ok(until(nour, "!!document.querySelector('.sh-space')"), "and forward the list")
    w.end("whole way")

def the_client(p):
    w = Client(p); nour, tarek = w.open("nour", notebook=True), w.at("tarek"); sees(nour, "عميل أول"); nour.locator(".sh-list .sh-open").click(); heading(nour, "عميل أول")
    ok(btn(tarek, "أرشفة").count() == 0 and btn(tarek, "تعديل الاسم").count() == 1, "the partner can rename, not archive")
    btn(tarek, "تعديل الاسم").click(); tarek.fill("#sh-cn", '<b>مقهى "ركن"</b>'); btn(tarek, "حفظ").click(); ok(heading(nour, '<b>مقهى "ركن"</b>') and nour.locator("#sh h2 b").count() == 0, "a new name shows at both, as text")
    # two people rename at once
    btn(nour, "تعديل الاسم").click(); nour.fill("#sh-cn", "اسم نور"); w.db.rpc(w.tarek, "project_save", p_id=w.c, p_name="اسم طارق", p_version=1); nour.evaluate("shS.st[shClient].version=1"); btn(nour, "حفظ").click()
    ok(sees(nour, "تغيّر هذا قبل لحظات") and nour.input_value("#sh-cn") == "اسم نور" and w.clients() == ["اسم طارق"], "the later one is told, and nothing is lost"); btn(nour, "إلغاء").click()
    w.add("عمل طارق", ["طارق"], by=w.tarek); sees(nour, "عمل طارق"); btn(nour, "أرشفة").click(); btn(nour, "تأكيد الأرشفة").click(); ok(sees(nour, "على شريكك عمل مفتوح"), "not archived while the partner has open work there")
    btn(tarek, "تم التسليم").click(); sees(nour, "المفتوح 0"); btn(nour, "أرشفة").click(); btn(nour, "تأكيد الأرشفة").click(); ok(sees(nour, "لا عملاء بعد"), "then it is archived"); ok(sees(tarek, "هذا العميل غير متاح"), "and the partner's open page says so")
    btn(nour, "العملاء المؤرشفون").click(); sees(nour, "اسم طارق"); btn(nour, "استعادة").click(); ok(sees(nour, "عميل واحد") and heading(tarek, "اسم طارق"), "brought back, for both")
    ok(w.db.rpc(w.nour, "project_archived") == [], "and it is not in the archive")
    w.end("the client")

def trouble(p):
    w = Client(p); i = w.add("مقطع", ["نور"]); nour = w.at("nour")
    # answers that got lost
    w.sb.fail["project_item_save"] = "lost"; nour.fill("#sh-new-video", "وصل ولم يُجب"); nour.keyboard.press("Enter"); ok(sees(nour, "وصل ولم يُجب") and gone(nour, "لا يوجد رد"), "a video whose answer was lost shows, and the warning goes")
    w.sb.fail["project_item_save"] = "drop"; nour.fill("#sh-new-video", "لم يصل"); nour.keyboard.press("Enter"); ok(sees(nour, "لا يوجد رد") and nour.input_value("#sh-new-video") == "لم يصل", "one that never arrived stays typed"); btn(nour, "إضافة").first.click(); ok(until(nour, "[...document.querySelectorAll('.sh-n')].filter(e=>e.innerText==='لم يصل').length===1") and len(w.items()) == 3, "sent again: one video, not two")
    w.sb.fail["project_item_stage"] = 500; row(nour, "مقطع").locator("select").select_option("changes"); ok(sees(nour, "مشكلة في الخادم") and until(nour, "id=>document.getElementById('sh-st-'+id).value==='todo'", i), "a stage the server did not take goes back on the page"); w.sb.fail.clear()
    # the partner of an open form saves first
    row(nour, "مقطع").locator(".sh-open").click(); nour.fill("#sh-it", "مقطع نور"); rev = w.items()["مقطع"]["rev"]
    w.db.rpc(w.nour, "project_item_save", p_project=w.c, p_id=i, p_kind="video", p_title="مقطع من جهاز آخر", p_assignees=[w.ids["نور"]], p_rev=rev)
    ok(sees(nour, "الجديد من شريكك: مقطع من جهاز آخر") and nour.input_value("#sh-it") == "مقطع نور", "someone saved it meanwhile: theirs is shown, mine stays typed")
    btn(nour, "حفظ").click(); ok(sees(nour, "تغيّر هذا قبل لحظات") and "مقطع من جهاز آخر" in w.items(), "the first press does not write over it"); btn(nour, "حفظ").click(); ok(gone(nour, "الجديد من شريكك") and until(nour, "!document.querySelector('#sh-item')") and "مقطع نور" in w.items(), "the second one does, on purpose")
    # what is being typed when the partner changes something
    nour.fill("#sh-new-task", "نصف جملة"); w.add("من طارق", ["طارق"], by=w.tarek); ok(sees(nour, "من طارق") and nour.input_value("#sh-new-task") == "نصف جملة" and nour.evaluate("document.activeElement.id") == "sh-new-task", "typing goes on while the page changes")
    row(nour, "مقطع نور").locator(".sh-open").click(); nour.select_option("#sh-iw", label="طارق"); w.add("من طارق 2", ["طارق"], by=w.tarek); sees(nour, "من طارق 2"); ok(nour.evaluate("document.querySelector('#sh-iw').selectedOptions[0].text") == "طارق", "so does a chosen owner"); nour.keyboard.press("Escape"); ok(nour.locator("#sh-item").count() == 0, "Escape closes the form")
    # someone leaves: what was on them is on nobody, and anybody can take it
    w.db.rpc(w.tarek, "project_leave", p_project=w.sp); ok(sees(nour, "بلا مسؤول") and row(nour, "من طارق 2").locator("select").count() == 1, "work of someone who left is on nobody, and she can take it")
    other = w.open("sara", "#/shared/" + w.c); ok(sees(other, "مساحة مشتركة جديدة") and "مقطع" not in other.inner_text("body"), "a stranger with the address sees nothing")
    w.end("trouble")

def order(p):
    w = Client(p); w.add("بلا موعد"); w.add("بعيد", due=DAY(9)); w.add("متأخر قليلاً", due=DAY(-2)); nour = w.at("nour"); sees(nour, "بعيد")
    ok([t.split("\n")[0] for t in nour.locator(".sh-items li").all_inner_texts()] == ["متأخر قليلاً", "بعيد", "بلا موعد"], "the nearest date first, without a date last"); ok(nour.locator(".sh-late").count() == 1 and "(متأخر)" in nour.inner_text(".sh-late"), "late is said in words too")
    for n in range(12): w.client("عميل %d" % n)
    btn(nour, "‹ كل العملاء").click(); sees(nour, "عميل 11"); nour.wait_for_timeout(800); w.sb.calls.clear(); nour.wait_for_timeout(1500); ok({c[0] for c in w.sb.calls} == {"project_list"}, "13 clients: nothing is read again while nothing changes")
    w.add("جديد عند الأول"); nour.wait_for_timeout(1200); ok(sum(c[0] == "project_state" for c in w.sb.calls) == 1, "one client changed: only that one is read")
    w.end("order")

def looks(p):
    w = Client(p, "شركة طويلة الاسم جداً للإنتاج الإعلامي والتسويق الرقمي وصناعة المحتوى المرئي والمسموع"); w.add("فيديو بعنوان طويل جداً يشرح خطوات التسجيل في الدورة من البداية إلى النهاية", due=DAY(-1)); w.add("Intro reel v2", due=DAY(4)); w.add("x" * 90, ["طارق"], by=w.tarek, due=DAY(2)); w.add("مراجعة الصفحة", ["نور", "طارق"], "task", DAY(1))
    done = w.add("إعلان الافتتاح"); w.db.rpc(w.nour, "project_item_stage", p_project=w.c, p_id=done, p_from="todo", p_to="delivered")
    axe = open("npmm/node_modules/axe-core/axe.min.js", encoding="utf8").read()
    for width, scheme in ((360, "light"), (400, "dark"), (1280, "light"), (1280, "dark")):
        pg = w.at("nour", notebook=True, w=width, scheme=scheme); sees(pg, "مراجعة الصفحة"); tag = "%s-%s" % (width, scheme)
        for state in ("open", "edit", "done"):
            if state == "edit": row(pg, "Intro reel").locator(".sh-open").click(); pg.wait_for_selector("#sh-item")
            if state == "done": btn(pg, "المكتمل 1").click(); sees(pg, "إعلان الافتتاح")
            t = "%s-%s" % (tag, state); wide = pg.evaluate("[...document.querySelectorAll('#sh *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&(r.left<-1||r.right>innerWidth+1)}).map(e=>e.outerHTML.slice(0,80))"); ok(wide == [], t + ": nothing is wider than the screen %s" % wide[:2])
            small = pg.evaluate("[...document.querySelectorAll('#sh button,#sh input,#sh select')].filter(e=>e.getBoundingClientRect().height<(e.closest('.segs')?40:44)).map(e=>e.outerHTML.slice(0,80))"); ok(small == [], t + ": everything is big enough to press %s" % small[:2])
            ok(pg.locator("#sh .btn.primary").count() == (0 if state == "done" else 1), t + ": one main button")
            pg.evaluate(axe); bad = pg.evaluate("axe.run('#view',{resultTypes:['violations']}).then(r=>r.violations.map(v=>v.id+': '+v.nodes[0].html.slice(0,120)))"); ok(bad == [], t + ": accessibility %s" % bad[:3])
            if "--shots" in sys.argv: pg.screenshot(path="../build/work-%s.png" % t, full_page=True)
    w.end("looks")

run(whole_way, the_client, trouble, order, looks)
