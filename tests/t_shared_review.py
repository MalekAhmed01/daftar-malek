# What the review before real use found in the shared clients (#130, 44_shared.js and 45_shared_client.js). Each case was seen to go wrong before its fix.
from shared_client_kit import *
W = "عنوان لم يُحفظ"
def edit(pg, t): row(pg, t).locator(".sh-open").click(); pg.wait_for_selector("#sh-item")
def account(w, who, at="", **k):
    """somebody in the accounts page, where the shared clients really are"""
    w.sb.put(getattr(w, who), "config", "app", {"welcomed": True, "introDone": True, "seenRelease": LAST}); return w.tab(w.browser(site=BETA, html=BETA_HTML, **k), at)
def enter(pg, who):
    pg.fill("#bt-email", mail(who)); pg.fill("#bt-pw", PW); pg.click("#bt-go"); ok(until(pg, "typeof loaded!=='undefined'&&loaded&&!document.querySelector('#bt-login')"), "signed in")

def windows_over_a_form(p):
    w = Client(p); w.add("مقطع"); pg = w.at("nour", notebook=True); edit(pg, "مقطع"); pg.fill("#sh-item [name=t]", W)
    kept = lambda: pg.locator("#sh-item").count() == 1 and pg.input_value("#sh-item [name=t]") == W
    pg.evaluate("openEditor(tasks[0])"); pg.wait_for_timeout(200); pg.keyboard.press("Escape"); ok(until(pg, "document.querySelector('#overlay').hidden") and kept(), "Escape closes the task window over a form, not the form")
    pg.evaluate("openEditor(tasks[0])"); pg.wait_for_timeout(300); pg.go_back(); ok(until(pg, "document.querySelector('#overlay').hidden") and kept(), "and so does Back")
    pg.wait_for_timeout(300); pg.evaluate("openHdMenu()"); pg.wait_for_timeout(100); pg.keyboard.press("Escape"); pg.wait_for_timeout(100); ok(kept(), "the same with the header's menu")
    pg.focus("#sh-item [name=t]"); pg.keyboard.press("Escape"); ok(until(pg, "!document.querySelector('#sh-item')"), "with nothing over it, Escape still closes the form")
    w.end("windows over a form")

def failed_elsewhere(p):
    w = Client(p); w.add("مقطع"); pg = w.at("nour", notebook=True)
    w.sb.hold = lambda m, path, q: path.endswith("project_item_stage"); btn(pg, "تم التسليم").click(); wait_db(pg, lambda: w.sb.held); pg.evaluate("goView('today')")
    w.sb.hold = None; w.sb.fail["project_item_stage"] = 500; w.sb.release(); ok(toast(pg, "تعذّر الحفظ"), "a save that fails after leaving the page says so"); w.sb.fail.clear()
    w.end("failed elsewhere")

def saved_after_all(p):
    w = Client(p); w.add("مقطع"); pg = w.at("nour"); edit(pg, "مقطع"); pg.fill("#sh-item [name=t]", "مقطع معدّل")
    w.sb.fail.update(project_item_save="lost", project_list=500); btn(pg, "حفظ").click(); sees(pg, "لا يوجد رد")
    # sent again before any list came: the server refuses it as «changed», and it is the same edit
    asked = len(w.sb.calls); w.sb.hold = lambda m, path, q: path.endswith("project_list"); w.sb.fail.clear(); btn(pg, "حفظ").click(); wait_db(pg, lambda: any(c[0] == "project_item_save" for c in w.sb.calls[asked:])); w.sb.hold = None; w.sb.release()
    ok(sees(pg, "مقطع معدّل") and gone(pg, "فلم يتم الحفظ") and gone(pg, "لا يوجد رد") and pg.locator("#sh-item").count() == 0, "an edit that did arrive is not called unsaved when it is sent again: " + pg.inner_text("#view")[:200])
    # two saves with no answer, one after the other: the first did arrive, the second never did
    w.add("ثان"); sees(pg, "ثان"); w.sb.fail.update(project_item_stage="lost", project_list=500); btn(pg, "تم التسليم: مقطع معدّل").click(); sees(pg, "لا يوجد رد"); until(pg, "!shS.busy")
    w.sb.fail["project_item_stage"] = "drop"; btn(pg, "تم التسليم: ثان").click(); wait_db(pg, lambda: "project_item_stage" not in w.sb.fail); until(pg, "!shS.busy"); w.sb.fail.clear(); ok(sees(pg, "المكتمل 1"), "setup: the list answers, with the first delivery"); pg.wait_for_timeout(700)
    ok("لا يوجد رد" in row(pg, "ثان").inner_text() and w.items()["ثان"]["stage"] == "todo", "finding the first does not hide that the second was not saved")
    w.end("saved after all")

def stayed_then_removed(p):
    w = Client(p); pg = w.open("tarek"); sees(pg, "عميل أول"); btn(pg, "الأعضاء والرابط").click(); btn(pg, "مغادرة").click(); w.sb.fail["project_leave"] = 500; btn(pg, "تأكيد المغادرة").click(); sees(pg, "تعذّر الحفظ"); w.sb.fail.clear(); pg.wait_for_timeout(1300)
    w.db.rpc(w.nour, "project_member_remove", p_project=w.sp, p_person=w.ids["طارق"]); ok(sees(pg, "أزالك صاحبها"), "leaving failed, and later the owner removes me: the page says what happened")
    w.end("stayed then removed")

def third_joins(p):
    w = Client(p); w.add("مشتركة", ("نور", "طارق"), kind="task"); pg = w.at("nour"); edit(pg, "مشتركة"); pg.fill("#sh-item [name=t]", "مشتركة 2")
    w.db.rpc(w.sara, "project_invite_accept", p_token=w.token(), p_name="سارة"); ok(until(pg, "[...document.querySelectorAll('#sh-item option')].some(o=>o.textContent==='سارة')"), "setup: a third person joins while the form is open")
    btn(pg, "حفظ").click(); ok(sees(pg, "مشتركة 2") and set(w.items()["مشتركة 2"]["assignees"]) == {w.ids["نور"], w.ids["طارق"]}, "a new title does not put the task on who just came")
    edit(pg, "مشتركة 2"); pg.select_option("#sh-item [name=w]", value="all"); w.db.rpc(w.nour, "project_item_save", p_project=w.c, p_id=new(), p_kind="task", p_title="أخرى", p_assignees=[]); sees(pg, "أخرى")
    ok(pg.input_value("#sh-item [name=w]") == "all", "a choice that was made stays over a redraw")
    w.end("third joins")

def words(p):
    w = Client(p); w.add("مقطع"); w.add("مراجعة", kind="task"); pg = w.at("nour")
    ok(pg.get_by_role("button", name="تم التسليم: مقطع").count() == 1 and pg.get_by_role("button", name="تمت: مراجعة").count() == 1, "a screen reader hears which one a button finishes")
    ok(pg.locator("#view button.sh-open svg[aria-hidden=true]").count() == 2, "what opens has a sign for it")
    edit(pg, "مقطع"); ok("لن تستطيع التعديل" not in pg.inner_text("#sh-item"), "mine: nothing to warn about"); pg.select_option("#sh-item [name=w]", label="طارق"); ok(until(pg, "document.querySelector('#sh-item').innerText.includes('لن تستطيع التعديل')"), "handing it over says that I cannot change it after"); btn(pg, "إلغاء").click()
    pg.get_by_role("button", name="تم التسليم: مقطع").click(); pg.wait_for_selector("#toast button"); pg.locator("#toast button").click(); ok(wait_db(pg, lambda: w.items()["مقطع"]["stage"] == "todo") and sees(pg, "المفتوح 2"), "a delivery by mistake is undone from its message")
    ok(pg.evaluate("getComputedStyle(document.querySelector('[id^=sh-new-video]'),'::placeholder').color===getComputedStyle(document.querySelector('#view .sh-open small')).color"), "the line's own words are as dark as the other dim text")
    w.end("words")

def the_invite(p):
    w = World(p, joined=False); link = "#/invite/" + w.token(); pg = account(w, "tarek", link)
    ok(until(pg, "document.querySelector('#bt-login')&&document.querySelector('#bt-login').innerText.includes('نور')&&document.querySelector('#bt-login').innerText.includes('عملاء الفيديو')"), "the sign-in window says who invites, and to what: " + pg.inner_text("#bt-login")[:160])
    ok(pg.evaluate("(()=>{const w=document.querySelector('#bt-login'),p=document.getElementById(w.getAttribute('aria-describedby'));return !!p&&p.getAttribute('role')==='status'&&p.innerText.includes('نور')})()"), "and a screen reader is told")
    enter(pg, "tarek"); ok(sees(pg, "قبول الدعوة") and mail("tarek") in pg.inner_text("#sh"), "before it is accepted: with which account"); ok("اتفاقات" not in pg.inner_text("#sh"), "and nothing is promised that is not there")
    ok("يمكنك تغييره" in pg.inner_text("#sh-join"), "the name says who sees it, and that it can be changed")
    dead = account(w, "sara", "#/invite/" + "0" * 64); ok(until(dead, "document.querySelector('#bt-login')&&document.querySelector('#bt-login').innerText.includes('لم يعد')"), "a dead link says so there too")
    plain = account(w, "sara"); plain.wait_for_selector("#bt-login"); plain.wait_for_timeout(400); ok("دعو" not in plain.inner_text("#bt-login"), "with no invite the window is as before")
    nour = w.open("nour"); sees(nour, "إضافة عميل") or True; btn(nour, "الأعضاء والرابط").click(); ok(sees(nour, "يحتاج شريكك إلى حساب"), "the owner reads that the partner needs an account first")
    w.end("the invite")

def many_drafts(p):
    w = Client(p); pg = account(w, "nour"); enter(pg, "nour"); ok(until(pg, "ibxDocIn&&!!shS.list"), "setup")
    n = pg.evaluate("""()=>{const c=shS.list.find(x=>x.parent_id),st=shS.st[c.id];st.items=[...Array(5000)].map((_,i)=>({id:'d'+i,kind:'video',title:'x',stage:'draft',assignees:[st.me]}));
      const a=Object.keys(ibxChanges()).length,was=ibxDoc;ibxDoc={shared:Object.fromEntries([...Array(150)].map((_,i)=>['d'+i,'2027-01-01']))};const b=Object.keys(ibxChanges()).length;
      ibxDoc={shared:Object.fromEntries([...Array(3000)].map((_,i)=>['old'+i,null]))};const full=Object.keys(ibxChanges()).length;ibxDoc.shared.d7=null;const back=Object.keys(ibxChanges()).join();ibxDoc=was;return [a,b,full,back]}""")
    ok(n == [200, 50, 0, "d7"], "thousands of drafts put on me do not fill my own settings row: %s" % n)
    w.end("many drafts")

def names(p):
    w = Client(p); nour, tarek = w.open("nour"), w.open("tarek"); sees(nour, "عميل أول"); sees(tarek, "عميل أول"); [btn(x, "الأعضاء والرابط").click() for x in (nour, tarek)]
    # the name of the space: its owner
    ok(btn(tarek, "تعديل الاسم").count() == 0, "the partner does not rename the space"); btn(nour, "تعديل الاسم").click(); ok(nour.evaluate("document.activeElement.name") == "n" and nour.input_value("#sh-rename [name=n]") == "عملاء الفيديو", "the form opens with the name in it")
    nour.fill("#sh-rename [name=n]", "عملاء <b>الصور</b>"); nour.keyboard.press("Enter"); ok(sees(tarek, "عملاء <b>الصور</b>") and sees(nour, "عملاء <b>الصور</b>") and nour.locator("#sh-rename").count() == 0, "a new name of the space shows at both, as text")
    ok(until(nour, "document.activeElement.dataset.sh==='rename'"), "and the keyboard is back on its button")
    # somebody renamed it from another device meanwhile
    btn(nour, "تعديل الاسم").click(); nour.fill("#sh-rename [name=n]", "اسمي أنا"); w.db.rpc(w.nour, "project_save", p_id=w.sp, p_name="من جهازي الآخر", p_version=1); ok(sees(nour, "تغيّر أثناء تعديلك إلى: من جهازي الآخر"), "a change from elsewhere shows beside mine"); btn(nour, "حفظ").click(); ok(sees(nour, "تغيّر هذا قبل لحظات") and nour.input_value("#sh-rename [name=n]") == "اسمي أنا", "the first «save» is refused and keeps my words"); btn(nour, "حفظ").click(); ok(sees(tarek, "اسمي أنا"), "the second one is on purpose")
    # my own name
    btn(tarek, "تعديل اسمي").click(); ok(tarek.input_value("#sh-rename [name=n]") == "طارق" and nour.get_by_role("button", name=re.compile("تعديل اسمي")).count() == 1, "each of us changes only their own")
    tarek.fill("#sh-rename [name=n]", "نور"); btn(tarek, "حفظ").click(); ok(until(tarek, "document.querySelector('#sh-rename')?.innerText.includes('هذا الاسم مستخدم')") and tarek.input_value("#sh-rename [name=n]") == "نور", "a name that is taken is refused in the form, which keeps it")
    tarek.fill("#sh-rename [name=n]", "طارق الجديد"); tarek.evaluate("shRepaint()"); ok(tarek.input_value("#sh-rename [name=n]") == "طارق الجديد", "typed words stay over a redraw"); w.sb.fail["project_member_name"] = "lost"; btn(tarek, "حفظ").click()
    ok(sees(nour, "طارق الجديد") and sees(tarek, "طارق الجديد") and until(tarek, "!document.querySelector('#sh-rename')") and gone(tarek, "لا يوجد رد"), "saved though its answer was lost: the form closes, and both see it")
    btn(tarek, "تعديل اسمي").click(); n = len(w.sb.calls); btn(tarek, "حفظ").click(); ok(until(tarek, "!document.querySelector('#sh-rename')") and not [c for c in w.sb.calls[n:] if c[0] == "project_member_name"], "nothing changed: nothing is sent")
    btn(tarek, "تعديل اسمي").click(); tarek.fill("#sh-rename [name=n]", "لا"); tarek.keyboard.press("Escape"); ok(until(tarek, "!document.querySelector('#sh-rename')") and "طارق الجديد" in tarek.inner_text("#view"), "Escape leaves it as it was")
    # the database was not updated yet
    ask = w.sb.db.ask; w.sb.db.ask = lambda **k: (404, {"code": "PGRST202", "message": "Could not find the function"}) if k.get("fn") == "project_member_name" else ask(**k)
    btn(tarek, "تعديل اسمي").click(); tarek.fill("#sh-rename [name=n]", "مبكر"); btn(tarek, "حفظ").click(); ok(sees(tarek, "غير متاح على الخادم بعد"), "before the database has it, it says so"); w.sb.db.ask = ask
    # two forms are not one: the space's words are not put in mine
    btn(nour, "تعديل الاسم").click(); nour.fill("#sh-rename [name=n]", "اسم للمساحة"); btn(nour, "إلغاء").click(); btn(nour, "تعديل اسمي").click(); ok(nour.input_value("#sh-rename [name=n]") == "نور", "the two forms do not share their words")
    ok("يظهر لكل من في المساحة" in nour.inner_text("#sh-rename"), "the form says who sees it")
    # an error of one form does not stay when it is left for the other, or with the panel
    nour.fill("#sh-rename [name=n]", "طارق الجديد"); btn(nour, "حفظ").click(); sees(nour, "هذا الاسم مستخدم"); until(nour, "!shS.busy"); btn(nour, "تعديل الاسم").click(); ok("هذا الاسم مستخدم" not in nour.inner_text("#view"), "left for the space's name: the refusal of mine is gone"); ok("تعديل غير محفوظ" in nour.inner_text(".sh-panel"), "and my words are said to be there, not saved")
    btn(nour, "إلغاء").click(); btn(nour, "تعديل اسمي").click(); btn(nour, "حفظ").click(); sees(nour, "هذا الاسم مستخدم"); until(nour, "!shS.busy"); btn(nour, "الأعضاء والرابط").click(); ok("هذا الاسم مستخدم" not in nour.inner_text("#view"), "nor when the members are closed"); btn(nour, "الأعضاء والرابط").click(); btn(nour, "تعديل اسمي").click(); btn(nour, "حفظ").click(); sees(nour, "هذا الاسم مستخدم"); until(nour, "!shS.busy"); nour.evaluate("goView('shared')"); ok(until(nour, "!document.querySelector('#sh-rename')") and "هذا الاسم مستخدم" not in nour.inner_text("#view"), "nor when «المشتركون» is pressed"); btn(nour, "تعديل اسمي").click(); btn(nour, "إلغاء").click()
    # typing goes on while it is saved
    btn(nour, "تعديل اسمي").click(); w.sb.hold = lambda m, path, q: path.endswith("project_member_name"); nour.fill("#sh-rename [name=n]", "نور أحمد"); btn(nour, "حفظ").click(); wait_db(nour, lambda: w.sb.held); nour.fill("#sh-rename [name=n]", "نور أحمد علي"); w.sb.release(); ok(sees(tarek, "نور أحمد") and until(nour, "!shS.busy") and "تغيّر أثناء تعديلك" not in nour.inner_text("#view") and nour.input_value("#sh-rename [name=n]") == "نور أحمد علي", "my own saved name is not told as somebody else's change, and what was typed since stays")
    ok(nour.evaluate("document.documentElement.scrollWidth<=innerWidth"), "no sideways scroll on a phone")
    # the session ends: the form comes back with its words
    nour.evaluate("shForget(true)"); nour.evaluate("shPull(true)"); ok(until(nour, "document.querySelector('#sh-rename [name=n]')?.value==='نور أحمد علي'"), "after the session ended and came back, the form is open again")
    w.end("names")

def refused_and_back(p):
    w = Client(p); w.add("مقطع"); pg = w.open("nour"); sees(pg, "عميل أول"); pg.locator(".sh-list .sh-open").click(); edit(pg, "مقطع"); pg.fill("#sh-item [name=t]", W); w.sb.hold = lambda m, path, q: path.endswith("project_item_save"); btn(pg, "حفظ").click(); wait_db(pg, lambda: w.sb.held)
    pg.go_back(); pg.wait_for_selector(".sh-space"); w.sb.hold = None; w.sb.fail["project_item_save"] = 500; w.sb.release(); ok(sees(pg, "تعذّر الحفظ"), "a save refused after Back to the list is said there"); w.sb.fail.clear()
    w.end("refused and back")

run(names, refused_and_back, windows_over_a_form, failed_elsewhere, saved_after_all, stayed_then_removed, third_joins, words, the_invite, many_drafts)
