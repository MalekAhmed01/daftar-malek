# One shared client (#115, 45_shared_client.js): its videos and tasks, for two people in two browsers on the real schema (shared_world.py).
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
    nour.fill("[id^=sh-new-video]", "فيديو تعريفي"); nour.keyboard.press("Enter")
    ok(sees(nour, "فيديو تعريفي") and until(nour, "document.querySelector('[id^=sh-new-video]').value===''"), "a new video is on the page and its line is empty"); i = w.items()["فيديو تعريفي"]
    ok((i["assignees"], i["due_on"], i["stage"], i["kind"]) == ([w.ids["نور"]], None, "todo", "video"), "it is on whoever added it")
    tarek = w.at("tarek"); ok(sees(tarek, "فيديو تعريفي") and "على نور" in row(tarek, "فيديو تعريفي").inner_text() and row(tarek, "فيديو تعريفي").locator("button,select").count() == 0, "the partner sees whose it is, and nothing to press on it")
    row(nour, "فيديو تعريفي").locator("select").select_option("draft"); ok(until(tarek, "document.querySelector('.sh-stage')?.innerText==='مسودة'"), "a new stage shows at the partner without a reload"); ok(w.items()["فيديو تعريفي"]["stage"] == "draft", "and is stored")
    btn(nour, "تم التسليم").click(); ok(sees(tarek, "المكتمل 1") and sees(nour, "المكتمل 1") and sees(nour, "المفتوح 0"), "delivered: both counts move")
    i = w.items()["فيديو تعريفي"]; ok((i["stage"], i["done_by"], i["done_on"]) == ("delivered", w.ids["نور"], DAY(0)), "with who and when")
    btn(tarek, "المكتمل 1").click(); ok(sees(tarek, "تم تسليمه") and "نور" in row(tarek, "فيديو تعريفي").inner_text() and row(tarek, "فيديو تعريفي").get_by_role("button").count() == 0, "the partner reads who delivered it")
    btn(nour, "المكتمل 1").click(); btn(nour, "تراجع").click(); ok(sees(nour, "المكتمل 0") and sees(tarek, "المكتمل 0") and w.items()["فيديو تعريفي"]["done_on"] is None, "and taking it back moves both again")
    # editing: name, owner, date
    btn(tarek, "المفتوح 1").click(); btn(nour, "المفتوح 1").click(); row(nour, "فيديو تعريفي").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "فيديو الافتتاح"); nour.select_option("#sh-item [name=w]", label="طارق"); nour.evaluate("d=>{const e=document.querySelector('#sh-item [name=d]');e.value=d}", DAY(3)); btn(nour, "حفظ").click()
    ok(sees(tarek, "فيديو الافتتاح") and sees(nour, "على طارق"), "a new title and owner, at both"); i = w.items()["فيديو الافتتاح"]; ok((i["assignees"], i["due_on"]) == ([w.ids["طارق"]], DAY(3)), "stored with its date")
    ok(row(nour, "فيديو الافتتاح").locator("button,select").count() == 0, "it is his now, so she only reads it")
    # a task for both of them, finished by one
    tarek.fill("[id^=sh-new-task]", "مراجعة مشتركة"); tarek.keyboard.press("Enter"); sees(tarek, "مراجعة مشتركة"); row(tarek, "مراجعة مشتركة").locator(".sh-open").click(); tarek.select_option("#sh-item [name=w]", value="all"); btn(tarek, "حفظ").click()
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
    btn(tarek, "تعديل الاسم").click(); tarek.fill("#sh-rename [name=n]", '<b>مقهى "ركن"</b>'); btn(tarek, "حفظ").click(); ok(heading(nour, '<b>مقهى "ركن"</b>') and nour.locator("#sh h2 b").count() == 0, "a new name shows at both, as text")
    # two people rename at once
    btn(nour, "تعديل الاسم").click(); nour.fill("#sh-rename [name=n]", "اسم نور"); w.db.rpc(w.tarek, "project_save", p_id=w.c, p_name="اسم طارق", p_version=1); ok(sees(nour, "تغيّر أثناء تعديلك إلى: اسم طارق"), "the partner's new name shows beside mine"); btn(nour, "حفظ").click()
    ok(sees(nour, "تغيّر هذا قبل لحظات") and nour.input_value("#sh-rename [name=n]") == "اسم نور" and w.clients() == ["اسم طارق"], "the later one is told, and nothing is lost"); btn(nour, "إلغاء").click()
    w.add("عمل طارق", ["طارق"], by=w.tarek); sees(nour, "عمل طارق"); btn(nour, "أرشفة").click(); btn(nour, "تأكيد الأرشفة").click(); ok(sees(nour, "على شريكك عمل مفتوح"), "not archived while the partner has open work there")
    btn(tarek, "تم التسليم").click(); sees(nour, "المفتوح 0"); btn(nour, "أرشفة").click(); btn(nour, "تأكيد الأرشفة").click(); ok(sees(nour, "لا عملاء بعد"), "then it is archived"); ok(sees(tarek, "هذا العميل غير متاح"), "and the partner's open page says so")
    btn(nour, "العملاء المؤرشفون").click(); sees(nour, "اسم طارق"); btn(nour, "استعادة").click(); ok(sees(nour, "عميل واحد") and heading(tarek, "اسم طارق"), "brought back, for both")
    ok(w.db.rpc(w.nour, "project_archived") == [], "and it is not in the archive")
    w.end("the client")

def trouble(p):
    w = Client(p); i = w.add("مقطع", ["نور"]); nour = w.at("nour")
    # answers that got lost
    w.sb.fail["project_item_save"] = "lost"; nour.fill("[id^=sh-new-video]", "وصل ولم يُجب"); nour.keyboard.press("Enter"); ok(sees(nour, "وصل ولم يُجب") and gone(nour, "لا يوجد رد"), "a video whose answer was lost shows, and the warning goes")
    w.sb.fail["project_item_save"] = "drop"; nour.fill("[id^=sh-new-video]", "لم يصل"); nour.keyboard.press("Enter"); ok(sees(nour, "لا يوجد رد") and nour.input_value("[id^=sh-new-video]") == "لم يصل", "one that never arrived stays typed"); btn(nour, "إضافة").first.click(); ok(until(nour, "[...document.querySelectorAll('.sh-n')].filter(e=>e.innerText==='لم يصل').length===1") and len(w.items()) == 3, "sent again: one video, not two")
    w.sb.fail["project_item_stage"] = 500; row(nour, "مقطع").locator("select").select_option("changes"); ok(sees(nour, "مشكلة في الخادم") and until(nour, "id=>document.getElementById('sh-st-'+id).value==='todo'", i), "a stage the server did not take goes back on the page"); w.sb.fail.clear()
    # the partner of an open form saves first
    row(nour, "مقطع").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "مقطع نور"); rev = w.items()["مقطع"]["rev"]
    w.db.rpc(w.nour, "project_item_save", p_project=w.c, p_id=i, p_kind="video", p_title="مقطع من جهاز آخر", p_assignees=[w.ids["نور"]], p_rev=rev)
    ok(sees(nour, "تغيّر أثناء تعديلك إلى: مقطع من جهاز آخر") and nour.input_value("#sh-item [name=t]") == "مقطع نور", "someone saved it meanwhile: theirs is shown, mine stays typed")
    btn(nour, "حفظ").click(); ok(sees(nour, "تغيّر هذا قبل لحظات") and "مقطع من جهاز آخر" in w.items(), "the first press does not write over it"); btn(nour, "حفظ").click(); ok(gone(nour, "تغيّر أثناء تعديلك") and until(nour, "!document.querySelector('#sh-item')") and "مقطع نور" in w.items(), "the second one does, on purpose")
    # what is being typed when the partner changes something
    nour.fill("[id^=sh-new-task]", "نصف جملة"); w.add("من طارق", ["طارق"], by=w.tarek); ok(sees(nour, "من طارق") and nour.input_value("[id^=sh-new-task]") == "نصف جملة" and nour.evaluate("document.activeElement.id").startswith("sh-new-task"), "typing goes on while the page changes")
    row(nour, "مقطع نور").locator(".sh-open").click(); nour.select_option("#sh-item [name=w]", label="طارق"); w.add("من طارق 2", ["طارق"], by=w.tarek); sees(nour, "من طارق 2"); ok(nour.evaluate("document.querySelector('#sh-item [name=w]').selectedOptions[0].text") == "طارق", "so does a chosen owner"); nour.keyboard.press("Escape"); ok(nour.locator("#sh-item").count() == 0, "Escape closes the form")
    # someone leaves: what was on them is on nobody, and anybody can take it
    w.db.rpc(w.tarek, "project_leave", p_project=w.sp); ok(sees(nour, "بلا مسؤول") and row(nour, "من طارق 2").locator("select").count() == 1, "work of someone who left is on nobody, and she can take it")
    other = w.open("sara", "#/shared/" + w.c); ok(sees(other, "مساحة مشتركة جديدة") and "مقطع" not in other.inner_text("body"), "a stranger with the address sees nothing")
    w.end("trouble")

def forms(p):
    """what the review of the first version found"""
    w = Client(p); a, b = w.add("الأول", due=DAY(1)), w.add("الثاني", due=DAY(5)); nour = w.at("nour"); sees(nour, "الثاني")
    row(nour, "الأول").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "كتابة لم تُحفظ"); row(nour, "الثاني").locator(".sh-open").click()
    ok(until(nour, "document.querySelector('#sh-item [name=t]')?.value==='الثاني'") and nour.input_value("#sh-item [name=d]") == DAY(5), "another item's form opens with its own title and date")
    # only the owner changes, and it never arrives
    w.sb.fail["project_item_save"] = "drop"; nour.select_option("#sh-item [name=w]", label="طارق"); btn(nour, "حفظ").click(); ok(sees(nour, "لا يوجد رد") and nour.locator("#sh-item").count() == 1, "a hand-over that never arrived is not called saved")
    w.sb.fail["project_item_save"] = "lost"; btn(nour, "حفظ").click(); ok(until(nour, "!document.querySelector('#sh-item')") and gone(nour, "لا يوجد رد") and w.items()["الثاني"]["assignees"] == [w.ids["طارق"]], "one that arrived without an answer is")
    # the undo of a delete, pressed while the page is still busy
    row(nour, "الأول").locator(".sh-open").click(); w.sb.hold = lambda m, path, q: path.endswith("project_list"); btn(nour, "حذف").click(); btn(nour, "تأكيد الحذف").click(); nour.wait_for_selector("#toast button"); nour.locator("#toast button").click(); nour.wait_for_timeout(300); w.sb.release()
    ok(toast(nour, "تمت الاستعادة") and sees(nour, "الأول") and "الأول" in w.items(), "undo pressed at once still brings it back")
    row(nour, "الأول").locator(".sh-open").click(); w.sb.fail["project_item_archive"] = "lost"; btn(nour, "حذف").click(); btn(nour, "تأكيد الحذف").click(); ok(toast(nour, "تم الحذف") and nour.locator("#toast button").count() == 1, "a delete whose answer was lost can be undone too"); w.sb.fail["project_item_archive"] = "drop"; nour.locator("#toast button").click(); ok(toast(nour, "لم تتم الاستعادة"), "an undo that did not arrive says so"); nour.locator("#toast button").click(); ok(sees(nour, "الأول"), "and can be tried again")
    # the partner takes away what is being edited
    c = w.add("على الاثنين", ["نور", "طارق"], "task"); sees(nour, "على الاثنين"); row(nour, "على الاثنين").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "ما كتبته <i>"); w.db.rpc(w.tarek, "project_item_stage", p_project=w.c, p_id=c, p_from="todo", p_to="done")
    ok(sees(nour, "تم إغلاق التعديل") and "ما كتبته <i>" in nour.inner_text("#view") and nour.locator("#sh .btn.primary").count() == 1, "finished by the partner while I edit: it says so, with what I typed")
    # rename whose answer was lost
    btn(nour, "تعديل الاسم").click(); nour.fill("#sh-rename [name=n]", "اسم جديد"); w.sb.fail["project_save"] = "lost"; btn(nour, "حفظ").click(); ok(heading(nour, "اسم جديد") and gone(nour, "لا يوجد رد"), "a rename whose answer was lost")
    w.end("forms")

def three(p):
    w = Client(p); w.db.rpc(w.sara, "project_invite_accept", p_token=w.token(), p_name="سارة"); w.ids["سارة"] = [m["id"] for m in w.db.rpc(w.nour, "project_state", p_project=w.c)["members"] if m["name"] == "سارة"][0]
    w.add("على اثنين", ["نور", "طارق"], "task"); w.add("سيغادر صاحبه", ["سارة"], by=w.sara); tarek = w.at("tarek"); sees(tarek, "على اثنين")
    row(tarek, "على اثنين").locator(".sh-open").click(); tarek.fill("#sh-item [name=t]", "على اثنين، معدّل"); btn(tarek, "حفظ").click(); sees(tarek, "على اثنين، معدّل"); ok(sorted(w.items()["على اثنين، معدّل"]["assignees"]) == sorted([w.ids["نور"], w.ids["طارق"]]), "a new title leaves both of three on it")
    w.db.rpc(w.sara, "project_leave", p_project=w.sp); sees(tarek, "بلا مسؤول"); row(tarek, "سيغادر صاحبه").locator(".sh-open").click(); tarek.fill("#sh-item [name=t]", "بلا صاحب"); btn(tarek, "حفظ").click(); sees(tarek, "بلا صاحب"); ok(w.items()["بلا صاحب"]["assignees"] == [], "and work on nobody stays on nobody")
    # one client that the server cannot read does not stop the others
    c2 = w.client("عميل ثان"); btn(tarek, "‹ كل العملاء").click(); sees(tarek, "عميل ثان"); ask = w.sb.db.ask
    w.sb.db.ask = lambda **k: (500, {"message": "boom"}) if k.get("fn") == "project_state" and k["args"].get("p_project") == w.c else ask(**k)
    w.db.rpc(w.nour, "project_save", p_id=w.c, p_name="عميل أول 2", p_version=0); w.db.rpc(w.nour, "project_item_save", p_project=c2, p_id=new(), p_kind="video", p_title="وصل رغم ذلك", p_assignees=[w.ids["نور"]])
    ok(sees(tarek, "وصل رغم ذلك") and sees(tarek, "الخادم لا يستجيب"), "one client fails: the others go on, and the page says so"); w.sb.db.ask = ask; ok(gone(tarek, "الخادم لا يستجيب"), "and it recovers")
    w.end("three")

def order(p):
    w = Client(p); w.add("بلا موعد"); w.add("بعيد", due=DAY(9)); w.add("متأخر قليلاً", due=DAY(-2)); nour = w.at("nour"); sees(nour, "بعيد")
    ok([t.split("\n")[0] for t in nour.locator(".sh-items li").all_inner_texts()] == ["متأخر قليلاً", "بعيد", "بلا موعد"], "the nearest date first, without a date last"); ok(nour.locator(".sh-late").count() == 1 and "(متأخر)" in nour.inner_text(".sh-late"), "late is said in words too")
    for n in range(12): w.client("عميل %d" % n)
    btn(nour, "‹ كل العملاء").click(); sees(nour, "عميل 11"); nour.wait_for_timeout(800); w.sb.calls.clear(); nour.wait_for_timeout(1500); ok({c[0] for c in w.sb.calls} == {"project_list"}, "13 clients: nothing is read again while nothing changes")
    w.add("جديد عند الأول"); nour.wait_for_timeout(1200); ok(sum(c[0] == "project_state" for c in w.sb.calls) == 1, "one client changed: only that one is read")
    w.end("order")

def nothing_changed(p):
    """«حفظ» with nothing changed is not a save: the server would number it, and refuse the next real edit"""
    w = Client(p); w.add("مقطع"); nour = w.at("nour"); saves = lambda: len([c for c in w.sb.calls if c[0] in ("project_item_save", "project_save")]); n = saves()
    row(nour, "مقطع").locator(".sh-open").click(); btn(nour, "حفظ").click(); ok(until(nour, "!document.querySelector('#sh-item')") and saves() == n, "nothing changed: the form closes and nothing is sent")
    btn(nour, "تعديل الاسم").click(); btn(nour, "حفظ").click(); ok(until(nour, "!document.querySelector('#sh-rename')") and saves() == n, "the client's name too")
    row(nour, "مقطع").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "مقطع جديد"); btn(nour, "حفظ").click(); ok(sees(nour, "مقطع جديد") and "مقطع جديد" in w.items(), "the next edit is saved")
    # a page from before this did send it: the number moved and nobody was told
    w.db.admin("update public.project_items set rev = rev + 1"); row(nour, "مقطع جديد").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "مقطع أخير"); btn(nour, "حفظ").click(); ok(sees(nour, "تغيّر هذا قبل لحظات"), "refused once: the page had an old number"); btn(nour, "حفظ").click(); ok(until(nour, "!document.querySelector('#sh-item')") and "مقطع أخير" in w.items(), "it reads the client again, and the second press is saved")
    w.end("nothing changed")

def late_check(p):
    """an answer that was lost is looked for at the next pull: that must not touch what the person is doing by then"""
    w = Client(p); w.add("الأول"); w.add("الثاني"); nour = w.at("nour")
    row(nour, "الأول").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "الأول معدّل"); w.sb.fail.update(project_item_save="lost", project_list=500); btn(nour, "حفظ").click(); ok(sees(nour, "لا يوجد رد"), "setup: the answer was lost, and the list does not come")
    btn(nour, "إلغاء").click(); row(nour, "الثاني").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "ما أكتبه الآن"); w.sb.fail.clear(); ok(sees(nour, "الأول معدّل"), "the list comes back, with the first save"); nour.wait_for_timeout(700)
    ok(nour.locator("#sh-item").count() == 1 and nour.input_value("#sh-item [name=t]") == "ما أكتبه الآن", "the form that is open by then stays, with what is typed"); nour.keyboard.press("Escape")
    # the refusal of a later change is not hidden by it
    i = w.items(); w.sb.fail.update(project_item_stage="lost", project_list=500); row(nour, "الأول معدّل").locator("select").select_option("draft"); sees(nour, "لا يوجد رد"); w.db.rpc(w.nour, "project_item_stage", p_project=w.c, p_id=i["الثاني"]["id"], p_from="todo", p_to="doing"); w.sb.fail.clear()
    row(nour, "الثاني").get_by_role("button", name="تم التسليم", exact=True).click(); nour.wait_for_timeout(1500); ok("تغيّر هذا قبل لحظات" in nour.inner_text("#view") or w.items()["الثاني"]["stage"] == "delivered", "the second change was refused: the page says so: " + w.items()["الثاني"]["stage"])
    # the same for something new: found late, it must not take away the refusal of what was pressed since
    w.sb.fail.update(project_item_save="lost", project_list=500); nour.fill("[id^=sh-new-task]", "مهمة وصلت"); nour.keyboard.press("Enter"); sees(nour, "لا يوجد رد"); i = w.items()["الأول معدّل"]; w.db.rpc(w.nour, "project_item_stage", p_project=w.c, p_id=i["id"], p_from=i["stage"], p_to="changes"); w.sb.fail.clear()
    row(nour, "الأول معدّل").get_by_role("button", name="تم التسليم", exact=True).click(); ok(sees(nour, "مهمة وصلت") and ("تغيّر هذا قبل لحظات" in nour.inner_text("#view") or w.items()["الأول معدّل"]["stage"] == "delivered"), "the new task is found, and the refusal is still said: " + w.items()["الأول معدّل"]["stage"])
    w.end("late check")

IN_SIGHT = """()=>{const e=document.querySelector('#sh .sh-warn[role=alert]');if(!e)return 'none';const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight}"""
def errors_in_sight(p):
    w = Client(p); [w.add("فيديو %d" % i) for i in range(8)]; w.add("مهمة قديمة", kind="task"); nour = w.at("nour", w=390, h=844)
    w.sb.fail["project_item_save"] = 500; nour.fill("[id^=sh-new-task]", "مهمة جديدة"); nour.keyboard.press("Enter"); sees(nour, "مشكلة في الخادم"); nour.wait_for_timeout(300)
    ok(nour.evaluate(IN_SIGHT) is True and nour.evaluate("()=>{const a=document.querySelector('#sh .sh-warn[role=alert]').getBoundingClientRect(),b=document.querySelector('[id^=sh-new-task]').getBoundingClientRect();return Math.abs(a.top-b.bottom)<60}"), "a task that was not saved, under a long list: it says so under its line"); w.sb.fail.clear(); btn(nour, "إضافة").last.click(); sees(nour, "مهمة جديدة")
    w.sb.fail["project_item_stage"] = 500; row(nour, "مهمة قديمة").get_by_role("button", name="تمت", exact=True).click(); sees(nour, "مشكلة في الخادم"); nour.wait_for_timeout(300); ok(nour.evaluate(IN_SIGHT) is True and "مشكلة في الخادم" in row(nour, "مهمة قديمة").inner_text(), "a row's own change: in the row"); w.sb.fail.clear()
    # an error about a row far above, while typing in the line below: the page stays, the message says it
    w.sb.hold = lambda m, path, q: "project_item_stage" in path; nour.evaluate("scrollTo(0,0)"); row(nour, "فيديو 0").get_by_role("button", name="تم التسليم", exact=True).click(); wait_db(nour, lambda: w.sb.held); nour.locator("[id^=sh-new-task]").click(); nour.keyboard.type("أكتب"); at = nour.evaluate("scrollY")
    [r.fulfill(status=500, headers={"access-control-allow-origin": "*", "content-type": "application/json"}, body="{}") for r in w.sb.held]; w.sb.held = []; w.sb.hold = None; ok(toast(nour, "مشكلة في الخادم") and abs(nour.evaluate("scrollY") - at) < 30 and nour.input_value("[id^=sh-new-task]") == "أكتب", "typing elsewhere: the page stays where it is, and the message says what failed")
    nour.keyboard.press("Enter"); sees(nour, "أكتب"); until(nour, "!shS.busy"); ok("مشكلة في الخادم" in row(nour, "فيديو 0").inner_text(), "adding that line does not take away an error that was not seen yet"); nour.evaluate("document.activeElement.blur()"); ok(until(nour, "(%s)()===true" % IN_SIGHT, ms=2500), "and it is brought into sight when the typing ends")
    # the partner finishes what I am editing: my words are in the note, so the note must be seen
    w.add("على اثنين", ("نور", "طارق"), "task"); sees(nour, "على اثنين"); row(nour, "على اثنين").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "كلام كتبته"); w.db.rpc(w.tarek, "project_item_stage", p_project=w.c, p_id=w.items()["على اثنين"]["id"], p_from="todo", p_to="done")
    ok(sees(nour, "ما كتبته: كلام كتبته") and until(nour, "(%s)()===true" % IN_SIGHT, ms=2000), "the form is gone: the note with my words is on the screen"); ok(nour.evaluate("document.querySelectorAll('#sh .sh-warn[role=alert]').length") == 1, "once")
    w.end("errors in sight")

def quick_presses(p):
    """one change at a time: a press while a save is on its way says to wait, and nothing is lost"""
    w = Client(p); [w.add(t, kind="task") for t in ("مونتاج", "تصوير")]; w.add("مقطع"); nour = w.at("nour"); hold = lambda fn: setattr(w.sb, "hold", lambda m, path, q: fn in path)
    hold("project_item_stage"); row(nour, "مونتاج").get_by_role("button", name="تمت", exact=True).click(); wait_db(nour, lambda: w.sb.held); row(nour, "تصوير").get_by_role("button", name="تمت", exact=True).click()
    ok(toast(nour, "انتظر"), "a second «done» while the first is saved: it says to wait: " + nour.inner_text("#toast")); row(nour, "مقطع").locator("select").select_option("draft"); ok(until(nour, "id=>document.getElementById('sh-st-'+id).value==='todo'", w.items()["مقطع"]["id"]), "a stage chosen meanwhile goes back in the list")
    w.sb.release(); ok(until(nour, "!shS.busy") and {k: v["stage"] for k, v in w.items().items()} == {"مونتاج": "done", "تصوير": "todo", "مقطع": "todo"}, "the first is saved, the others are as the page shows them"); row(nour, "تصوير").get_by_role("button", name="تمت", exact=True).click(); ok(until(nour, "!shS.busy") and wait_db(nour, lambda: w.items()["تصوير"]["stage"] == "done"), "pressed again, the second is done too")
    # a form that is being saved keeps its words, also when it fails
    row(nour, "مقطع").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "عنوان طويل كتبته"); hold("project_item_save"); btn(nour, "حفظ").click(); wait_db(nour, lambda: w.sb.held); btn(nour, "‹ كل العملاء").click(); ok(toast(nour, "انتظر"), "leaving while it is saved: it says to wait")
    [r.abort("connectionreset") for r in w.sb.held]; w.sb.held = []; w.sb.hold = None; ok(sees(nour, "لا يوجد رد") and nour.input_value("#sh-item [name=t]") == "عنوان طويل كتبته", "it failed: the words are still in the form")
    # «nothing changed» after an error takes the error away, and an error is there once, also with the client's name being edited
    nour.fill("#sh-item [name=t]", "مقطع"); btn(nour, "حفظ").click(); ok(until(nour, "!document.querySelector('#sh-item')") and "لا يوجد رد" not in nour.inner_text("#view"), "put back as it was: no old error stays")
    btn(nour, "تعديل الاسم").click(); w.sb.fail["project_item_stage"] = 500; row(nour, "مقطع").locator("select").select_option("doing"); sees(nour, "مشكلة في الخادم"); ok(nour.evaluate("document.querySelectorAll('#sh .sh-warn[role=alert]').length") == 1, "with the name open too, one error is one message"); w.sb.fail.clear()
    # the undo of a delete is the only way back: a press right after it does not take it away
    w.sb.fail.clear(); btn(nour, "إلغاء").click(); w.add("سيُحذف"); sees(nour, "سيُحذف"); row(nour, "سيُحذف").locator(".sh-open").click(); btn(nour, "حذف").click(); hold("project_list"); btn(nour, "تأكيد الحذف").click(); until(nour, "!!document.querySelector('#toast button')"); btn(nour, "‹ كل العملاء").click(); ok(nour.locator("#toast button").is_visible(), "a press while the list is asked for: «رجوع» stays: " + nour.inner_text("#toast")); w.sb.release(); until(nour, "!shS.busy")
    # neither Escape nor the switch at the top closes a form that is being saved
    row(nour, "مقطع").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "ما زلت أحفظه"); hold("project_item_save"); nour.keyboard.press("Enter"); wait_db(nour, lambda: w.sb.held); nour.keyboard.press("Escape"); nour.evaluate("goView('shared')"); ok(nour.locator("#sh-item").count() == 1, "Escape and the switch wait too")
    nour.locator("[id^=sh-new-video]").click(); nour.keyboard.type("أول"); w.sb.release(); sees(nour, "ما زلت أحفظه"); until(nour, "!shS.busy"); nour.keyboard.type(" وآخر"); ok(nour.input_value("[id^=sh-new-video]") == "أول وآخر", "the end of a save does not take the keyboard from another box: " + nour.input_value("[id^=sh-new-video]"))
    w.end("quick presses")
def same_title_two_clients(p):
    """a title is remembered for its own client: the same words in another client are another video"""
    w = Client(p); c2 = w.client("عميل ثان"); nour = w.at("nour"); titles = lambda c: [i["title"] for i in w.db.rpc(w.nour, "project_state", p_project=c)["items"]]
    w.sb.fail.update(project_item_save="lost", project_list=500); nour.fill("[id^=sh-new-video]", "Reel 1"); nour.keyboard.press("Enter"); ok(sees(nour, "لا يوجد رد"), "setup: saved in the first client, and the page does not know")
    btn(nour, "‹ كل العملاء").click(); nour.locator(".sh-open", has_text="عميل ثان").click(); heading(nour, "عميل ثان"); nour.fill("[id^=sh-new-video]", "Reel 1"); nour.keyboard.press("Enter"); until(nour, "!shS.busy"); w.sb.fail.clear()
    ok(toast(nour, "تمت إضافة «Reel 1»"), "the first one is found"); nour.wait_for_timeout(700); ok(titles(w.c) == ["Reel 1"] and (titles(c2) == ["Reel 1"] or nour.input_value("[id^=sh-new-video]") == "Reel 1"), "and the second is saved, or still typed: %s %s" % (titles(c2), nour.input_value("[id^=sh-new-video]")))
    if nour.input_value("[id^=sh-new-video]"): nour.press("[id^=sh-new-video]", "Enter")
    ok(wait_db(nour, lambda: titles(c2) == ["Reel 1"]) and titles(w.c) == ["Reel 1"] and until(nour, "document.querySelector('[id^=sh-new-video]').value===''"), "each client has its own")
    w.end("same title, two clients")

def words_kept(p):
    """what is typed and not saved is there after a look elsewhere"""
    w = Client(p); c2 = w.client("عميل ثان"); i = w.add("مقطع", due=DAY(4)); nour = w.open("nour", notebook=True, w=390); sees(nour, "عميل ثان"); box = "[data-shadd] input"; val = lambda q: nour.input_value(q) if nour.locator(q).count() else None
    nour.fill(box, "نصف اسم عميل"); nour.locator(".sh-open", has_text="عميل أول").click(); heading(nour, "عميل أول"); nour.fill("[id^=sh-new-video]", "نصف عنوان"); nour.fill("[id^=sh-new-task]", "نصف مهمة")
    btn(nour, "المكتمل 0").click(); sees(nour, "لم يكتمل شيء بعد"); btn(nour, "المفتوح 1").click(); ok((val("[id^=sh-new-video]"), val("[id^=sh-new-task]")) == ("نصف عنوان", "نصف مهمة"), "half a title, after a look at what is done")
    btn(nour, "‹ كل العملاء").click(); ok(until(nour, "document.querySelector('[data-shadd] input')?.value==='نصف اسم عميل'"), "half a client's name, after opening a client")
    nour.locator(".sh-open", has_text="عميل ثان").click(); heading(nour, "عميل ثان"); ok(val("[id^=sh-new-video]") == "", "what was typed for one client is not in another"); btn(nour, "‹ كل العملاء").click(); nour.locator(".sh-open", has_text="عميل أول").click(); heading(nour, "عميل أول"); ok(val("[id^=sh-new-video]") == "نصف عنوان", "and is in its own")
    # the form of an item: Back by mistake, then forward
    row(nour, "مقطع").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "مقطع بعنوان أطول"); nour.go_back(); nour.wait_for_selector(".sh-space"); nour.keyboard.press("Escape"); nour.go_forward(); ok(until(nour, "document.querySelector('#sh-item [name=t]')?.value==='مقطع بعنوان أطول'"), "Back and forward: the form is open with the words")
    # another page of the notebook, and in through the list. Meanwhile the date was changed from another device
    nour.evaluate("goView('today')"); sees(nour, "مهمة خاصة"); w.db.rpc(w.nour, "project_item_save", p_project=w.c, p_id=i, p_kind="video", p_title="مقطع", p_assignees=[w.ids["نور"]], p_due=DAY(8), p_rev=w.items()["مقطع"]["rev"])
    nour.evaluate("goView('shared')"); nour.locator(".sh-open", has_text="عميل أول").click(); heading(nour, "عميل أول"); ok(nour.locator("#sh-item").count() == 0, "the client opens on its list"); until(nour, "d=>shItem(d[0]).i.due_on===d[1]", [i, DAY(8)]); row(nour, "مقطع").locator(".sh-open").click()
    ok(val("#sh-item [name=t]") == "مقطع بعنوان أطول" and "لم يتم حفظه بعد" in nour.inner_text("#sh-item") and val("#sh-item [name=d]") == DAY(8), "the item opens with the words, says that they are not saved, and has the new date")
    ok("تغيّر أثناء تعديلك" in nour.inner_text("#sh-item"), "and that it changed since"); btn(nour, "حفظ").click(); ok(sees(nour, "تغيّر هذا قبل لحظات") and w.items().get("مقطع", {}).get("due_on") == DAY(8), "the first press does not write over the other device")
    btn(nour, "إلغاء").click(); row(nour, "مقطع").locator(".sh-open").click(); ok(val("#sh-item [name=t]") == "مقطع" and "لم يتم حفظه بعد" not in nour.inner_text("#sh-item"), "cancelled: it opens with what is stored"); nour.fill("#sh-item [name=t]", "مقطع محفوظ"); btn(nour, "حفظ").click(); sees(nour, "مقطع محفوظ"); row(nour, "مقطع محفوظ").locator(".sh-open").click(); ok(val("#sh-item [name=t]") == "مقطع محفوظ" and "لم يتم حفظه بعد" not in nour.inner_text("#sh-item"), "so does a saved one")
    # finished by somebody else while the form is closed and its words wait
    c = w.add("على اثنين", ("نور", "طارق"), "task"); sees(nour, "على اثنين"); row(nour, "على اثنين").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "كلام ينتظر"); btn(nour, "المكتمل 0").click(); w.db.rpc(w.tarek, "project_item_stage", p_project=w.c, p_id=c, p_from="todo", p_to="done"); ok(sees(nour, "ما كتبته: كلام ينتظر"), "finished by the partner meanwhile: the words are said")
    # sent: nothing of it comes back
    btn(nour, "المفتوح 1").click(); nour.press("[id^=sh-new-video]", "Enter"); sees(nour, "نصف عنوان"); until(nour, "!shS.busy"); btn(nour, "المكتمل 1").click(); btn(nour, "المفتوح 2").click(); ok(val("[id^=sh-new-video]") == "" and val("[id^=sh-new-task]") == "نصف مهمة", "what was added does not come back in its line, the other line stays")
    w.end("words kept")

def session_ended(p):
    """the session ended by itself while typing: the same person finds the words after signing in, nobody else does"""
    def cut(w): w.sb.access.clear(); w.sb.refresh.clear()
    w = Client(p); w.add("مقطع"); nour = w.at("nour"); row(nour, "مقطع").locator(".sh-open").click(); nour.fill("#sh-item [name=t]", "عنوان طويل لم يتم حفظه"); nour.fill("[id^=sh-new-task]", "نصف مهمة"); cut(w)
    ok(sees(nour, "انتهت الجلسة") and "عنوان طويل" not in nour.inner_html("#view") and nour.locator("#sh-item").count() == 0, "the session ended: the page is closed"); login(nour, "nour")
    ok(until(nour, "document.querySelector('#sh-item [name=t]')?.value==='عنوان طويل لم يتم حفظه'") and nour.input_value("[id^=sh-new-task]") == "نصف مهمة", "the same person signs in: the form is open with the words"); btn(nour, "حفظ").click(); ok(sees(nour, "عنوان طويل لم يتم حفظه") and "عنوان طويل لم يتم حفظه" in w.items(), "and saves them")
    nour.fill("[id^=sh-new-video]", "كتبته نور"); cut(w); sees(nour, "انتهت الجلسة"); login(nour, "tarek"); heading(nour, "عميل أول"); ok(nour.input_value("[id^=sh-new-video]") == "" and nour.input_value("[id^=sh-new-task]") == "", "somebody else signs in: nothing of it")
    btn(nour, "تسجيل الخروج").click() if btn(nour, "تسجيل الخروج").count() else (btn(nour, "‹ كل العملاء").click(), btn(nour, "تسجيل الخروج").click()); login(nour, "nour"); sees(nour, "عميل أول"); ok(nour.evaluate("JSON.stringify([shS.typed,shS.kept])") == "[{},null]", "and it is gone for good: " + nour.evaluate("JSON.stringify([shS.typed,shS.kept])"))
    # two tabs: the one that did not notice it first keeps its words too
    two = w.tab(nour.context, "#/shared/" + w.c); sees(two, "الفيديوهات"); nour.evaluate("location.hash='#/shared/%s'" % w.c); sees(nour, "الفيديوهات"); nour.fill("[id^=sh-new-video]", "في التبويب الأول"); two.fill("[id^=sh-new-video]", "في التبويب الثاني"); cut(w); sees(nour, "تسجيل الدخول"); sees(two, "تسجيل الدخول"); login(two, "nour")
    ok(all(until(pg, "t=>[...document.querySelectorAll('[id^=sh-new-video]')].some(e=>e.value===t)", t) for pg, t in ((nour, "في التبويب الأول"), (two, "في التبويب الثاني"))), "both tabs have their words after signing in from one")
    # the beta: the notebook's own sign-in opens over the page
    w.sb.put(w.tarek, "config", "app", {"welcomed": True, "introDone": True, "seenRelease": LAST}); pg = w.tab(w.browser(site=BETA, html=BETA_HTML), "#/shared/" + w.c); enter = lambda: (pg.wait_for_selector("#bt-email"), pg.fill("#bt-email", mail("tarek")), pg.fill("#bt-pw", PW), pg.click("#bt-go")); enter(); sees(pg, "الفيديوهات")
    pg.fill("[id^=sh-new-video]", "كتبه طارق"); cut(w); pg.wait_for_selector("#bt-email"); until(pg, "!shS.uid"); enter(); ok(until(pg, "document.querySelector('[id^=sh-new-video]')?.value==='كتبه طارق'"), "the beta: the words are there after signing in again")
    w.end("session ended")

def not_loaded(p):
    """a client that did not load is not one that is gone"""
    w = Client(p); w.add("مقطع"); ask = w.sb.db.ask; w.sb.db.ask = lambda **k: (500, {"message": "boom"}) if k.get("fn") == "project_state" and k["args"].get("p_project") == w.c else ask(**k)
    nour = w.open("nour", "#/shared/" + w.c); ok(heading(nour, "عميل أول") and sees(nour, "لم يصل عمل هذا العميل بعد") and "غير متاح" not in nour.inner_text("#view") and "آخر نسخة" not in nour.inner_text("#view") and "تتكرر المحاولة" in nour.inner_text("#view"), "the server cannot read it now: its name, and that its work has not arrived"); ok(btn(nour, "كل العملاء").count() == 1, "with a way back")
    w.sb.db.ask = ask; ok(sees(nour, "مقطع"), "and it comes by itself"); nour.evaluate("location.hash='#/shared/'+crypto.randomUUID()"); ok(sees(nour, "هذا العميل غير متاح") and "ربما تمت أرشفته" in nour.inner_text("#view"), "one that is not in the list is not available"); w.end("not loaded")

def undo_stage(p):
    """«تراجع» after a delivery puts back the stage from before"""
    w = Client(p); i = w.add("مقطع"); w.db.rpc(w.nour, "project_item_stage", p_project=w.c, p_id=i, p_from="todo", p_to="changes"); nour = w.at("nour"); undo = lambda: (btn(nour, "المكتمل 1").click(), btn(nour, "تراجع").click(), sees(nour, "المكتمل 0"), btn(nour, "المفتوح 1").click())
    btn(nour, "تم التسليم").click(); sees(nour, "المكتمل 1"); undo(); ok(w.items()["مقطع"]["stage"] == "changes" and nour.input_value("#sh-st-" + i) == "changes", "it was at «تعديلات», and is again: " + w.items()["مقطع"]["stage"])
    btn(nour, "تم التسليم").click(); sees(nour, "المكتمل 1"); nour.reload(); sees(nour, "المفتوح 0"); undo(); ok(w.items()["مقطع"]["stage"] == "doing", "after a reload it is not known any more: in progress"); w.end("undo stage")

def keyboard_place(p):
    """the row the keyboard was on is not mine any more: the keyboard is on the open list, not at the top of the page"""
    w = Client(p); w.add("مقطع"); w.add("على اثنين", ("نور", "طارق"), "task"); nour = w.at("nour", w=1280); on = lambda: nour.evaluate("[document.activeElement.dataset.sh||document.activeElement.tagName,document.activeElement.getAttribute('aria-pressed')]")
    row(nour, "مقطع").locator(".sh-open").focus(); nour.keyboard.press("Enter"); nour.select_option("#sh-item [name=w]", label="طارق"); nour.locator("#sh-go-item").focus(); nour.keyboard.press("Enter"); ok(sees(nour, "على طارق") and until(nour, "!shS.busy"), "handed over"); ok(on() == ["tab", "true"], "the keyboard is on the open list: %s" % on())
    row(nour, "على اثنين").locator(".sh-open").focus(); w.db.rpc(w.tarek, "project_item_stage", p_project=w.c, p_id=w.items()["على اثنين"]["id"], p_from="todo", p_to="done"); sees(nour, "المكتمل 1"); ok(on() == ["tab", "true"], "also when the partner finishes the row it was on: %s" % on()); w.end("keyboard place")

def typed_while_saving(p):
    """the end of a save closes its form, but not on words typed after it was sent"""
    w = Client(p); w.add("مقطع"); nour = w.at("nour"); t = "#sh-item [name=t]"
    row(nour, "مقطع").locator(".sh-open").click(); nour.fill(t, "عنوان أول"); w.sb.hold = lambda m, path, q: "project_item_save" in path; nour.keyboard.press("Enter"); wait_db(nour, lambda: w.sb.held); nour.fill(t, "عنوان أول وزيادة"); w.sb.release(); wait_db(nour, lambda: "عنوان أول" in w.items()); until(nour, "!shS.busy")
    ok(nour.locator(t).count() == 1 and nour.input_value(t) == "عنوان أول وزيادة", "typed while it was being saved: the form stays with the words"); ok("تغيّر أثناء تعديلك" not in nour.inner_text("#sh-item"), "and my own save is not called a change by somebody else"); nour.keyboard.press("Enter"); ok(wait_db(nour, lambda: "عنوان أول وزيادة" in w.items()) and until(nour, "!document.querySelector('#sh-item')"), "and they are saved with one more press")
    row(nour, "عنوان أول وزيادة").locator(".sh-open").click(); nour.fill(t, "عنوان ثان"); w.sb.fail.update(project_item_save="lost", project_list=500); nour.keyboard.press("Enter"); sees(nour, "لا يوجد رد"); until(nour, "!shS.busy"); nour.fill(t, "عنوان ثان وزيادة"); w.sb.fail.clear(); ok(gone(nour, "لا يوجد رد"), "setup: the save is found late"); nour.wait_for_timeout(700)
    ok(nour.locator(t).count() == 1 and nour.input_value(t) == "عنوان ثان وزيادة", "typed after an answer that was lost: the same"); nour.keyboard.press("Enter"); ok(wait_db(nour, lambda: "عنوان ثان وزيادة" in w.items()), "and one press saves them"); w.end("typed while saving")

def drafts(p):
    """what the review of the kept words found"""
    w = Client(p); a = w.add("أول", ("نور", "طارق"), "task"); b = w.add("ثان", ("نور", "طارق"), "task"); v = w.add("مقطع"); c2 = w.client("عميل ثان"); nour = w.at("nour"); t = "#sh-item [name=t]"; item = lambda i: w.db.rpc(w.nour, "project_state", p_project=w.c)["items"][[x["id"] for x in w.db.rpc(w.nour, "project_state", p_project=w.c)["items"]].index(i)]
    # saved, and the list is slow: the form is gone at once, so nothing can be typed in it and come back later over the partner's
    row(nour, "أول").locator(".sh-open").click(); nour.fill(t, "أول معدّل"); w.sb.hold = lambda m, path, q: path.endswith("project_list"); nour.keyboard.press("Enter"); ok(until(nour, "!document.querySelector('#sh-item')&&shS.busy", ms=3000), "a saved form closes before the list comes"); w.sb.release(); sees(nour, "أول معدّل")
    # my own stage is not a change by somebody else
    row(nour, "مقطع").locator(".sh-open").click(); nour.fill(t, "مقطع أطول"); btn(nour, "المكتمل 0").click(); btn(nour, "المفتوح 3").click(); row(nour, "مقطع").locator("select").select_option("draft"); wait_db(nour, lambda: item(v)["stage"] == "draft"); until(nour, "!shS.busy"); row(nour, "مقطع").locator(".sh-open").click()
    ok(nour.input_value(t) == "مقطع أطول" and "تغيّر أثناء تعديلك" not in nour.inner_text("#sh-item"), "the stage I chose myself does not count as changed meanwhile"); btn(nour, "حفظ").click(); ok(wait_db(nour, lambda: item(v)["title"] == "مقطع أطول"), "and one press saves the words")
    # somebody else's change stays said when I then change the stage
    nour.wait_for_selector("#sh-item", state="detached"); row(nour, "مقطع أطول").locator(".sh-open").click(); nour.fill(t, "كتبته نور"); w.db.rpc(w.nour, "project_item_save", p_project=w.c, p_id=v, p_kind="video", p_title="مقطع من جهاز آخر", p_assignees=[w.ids["نور"]], p_rev=item(v)["rev"]); sees(nour, "تغيّر أثناء تعديلك"); btn(nour, "حفظ").click(); sees(nour, "تغيّر هذا قبل لحظات"); until(nour, "!shS.busy")
    btn(nour, "المكتمل 0").click(); btn(nour, "المفتوح 3").click(); row(nour, "مقطع من جهاز آخر").locator("select").select_option("changes"); wait_db(nour, lambda: item(v)["stage"] == "changes"); until(nour, "!shS.busy"); row(nour, "مقطع من جهاز آخر").locator(".sh-open").click(); ok("تغيّر أثناء تعديلك إلى: مقطع من جهاز آخر" in nour.inner_text("#sh-item"), "a change by another device is still said after my own stage"); btn(nour, "إلغاء").click()
    # from one client straight to another, with the cursor in the line for a new video
    nour.locator("[id^=sh-new-video]").click(); nour.keyboard.type("لعميل واحد"); nour.evaluate("c=>{location.hash='#/shared/'+c}", c2); heading(nour, "عميل ثان"); ok(nour.input_value("[id^=sh-new-video]") == "", "the words of one client do not land in the line of another"); nour.go_back(); heading(nour, "عميل أول"); ok(nour.input_value("[id^=sh-new-video]") == "لعميل واحد", "and are in their own")
    # two forms with words, and the partner finishes both while I look elsewhere
    for n, x in (("أول معدّل", "كلام أول"), ("ثان", "كلام ثان")): row(nour, n).locator(".sh-open").click(); nour.fill(t, x)
    btn(nour, "المكتمل 0").click(); w.sb.hold = lambda m, path, q: path.endswith("project_list"); [w.db.rpc(w.tarek, "project_item_stage", p_project=w.c, p_id=i, p_from="todo", p_to="done") for i in (a, b)]; w.sb.release(); ok(sees(nour, "كلام أول") and "كلام ثان" in nour.inner_text(".sh-warn"), "both are said: " + nour.inner_text(".sh-warn"))
    # a date only, and the row says that an edit waits
    i = w.add("بموعد", ("نور", "طارق"), "task", due=DAY(2)); btn(nour, "المفتوح 2").click(); row(nour, "بموعد").locator(".sh-open").click(); nour.fill("#sh-item [name=d]", DAY(6)); btn(nour, "المكتمل 2").click(); btn(nour, "المفتوح 2").click(); ok("تعديل غير محفوظ" in row(nour, "بموعد").inner_text() and "تعديل غير محفوظ" not in row(nour, "مقطع").inner_text(), "the row says that an edit waits there")
    nour.evaluate("shSay('')"); w.db.rpc(w.tarek, "project_item_stage", p_project=w.c, p_id=i, p_from="todo", p_to="done"); ok(sees(nour, "تم إغلاق التعديل"), "finished by the partner: said also when only the date was changed")
    w.end("drafts")

def words_and_lost_space(p):
    w = Client(p); w.add("مقطع", ("طارق",), by=w.tarek); tarek = w.at("tarek"); row(tarek, "مقطع").locator(".sh-open").click(); tarek.fill("#sh-item [name=t]", "كلام طارق"); w.db.rpc(w.nour, "project_member_remove", p_project=w.sp, p_person=w.ids["طارق"])
    ok(sees(tarek, "لم تعد مساحة") and "كلام طارق" in tarek.inner_text("#view"), "removed while typing: the message about the space has the words too")
    w.db.rpc(w.tarek, "project_invite_accept", p_token=w.token(), p_name="طارق"); sees(tarek, "الفيديوهات"); w.add("مقطع آخر", ("طارق",), by=w.tarek); sees(tarek, "مقطع آخر"); row(tarek, "مقطع آخر").locator(".sh-open").click(); tarek.fill("#sh-item [name=t]", "كلام أثناء الحفظ"); w.sb.hold = lambda m, path, q: "project_item_save" in path; tarek.keyboard.press("Enter"); wait_db(tarek, lambda: w.sb.held); w.db.rpc(w.nour, "project_member_remove", p_project=w.sp, p_person=w.ids["طارق"]); w.sb.release(); until(tarek, "!shS.busy")
    ok(sees(tarek, "لم تعد مساحة") and "كلام أثناء الحفظ" in tarek.inner_text("#view"), "removed while saving: the same, not that the work was finished"); w.end("words and a lost space")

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

run(whole_way, the_client, trouble, forms, nothing_changed, late_check, errors_in_sight, quick_presses, same_title_two_clients, words_kept, session_ended, not_loaded, undo_stage, keyboard_place, typed_while_saving, drafts, words_and_lost_space, three, order, looks)
