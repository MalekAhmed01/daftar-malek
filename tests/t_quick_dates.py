from harness import *
# #37: a date in the quick box is read, or the page says it was not: it never becomes today in silence.
# The clock is set to Tue 29 Dec 2026, so the days are fixed ones.
NOW = "new Date(2026,11,29,12,0)"
READ = "s=>{const r=qaDates(s,new Date(2026,11,29,12,0));return [r.day||'',r.due||'',r.rest,!!r.unread]}"
CASES = [  # typed, day, deadline, title, told "not read"
    ("تسليم الملف يوم 3 يناير", "2027-01-03", "", "تسليم الملف", 0),
    ("تسليم الملف في 3 يناير", "2027-01-03", "", "تسليم الملف", 0),
    ("تسليم الملف يوم ٣ يناير", "2027-01-03", "", "تسليم الملف", 0),
    ("تسليم الملف 3 يناير 2028", "2028-01-03", "", "تسليم الملف", 0),
    ("تسليم الملف يوم الأحد 3 يناير", "2027-01-03", "", "تسليم الملف", 0),
    ("تسليم الملف يوم 15", "2027-01-15", "", "تسليم الملف", 0),
    ("تسليم الملف يوم 30", "2026-12-30", "", "تسليم الملف", 0),
    ("تسليم الملف يوم 15 الشهر القادم", "2027-01-15", "", "تسليم الملف", 0),
    ("تسليم الملف يوم 15/1", "2027-01-15", "", "تسليم الملف", 0),
    ("تسليم الملف 25/1", "2027-01-25", "", "تسليم الملف", 0),
    ("يوم 15 تسليم الملف", "2027-01-15", "", "تسليم الملف", 0),
    ("متابعة بعد 3 أيام", "2027-01-01", "", "متابعة", 0),
    ("متابعة بعد ٣ أيام", "2027-01-01", "", "متابعة", 0),
    ("متابعة بعد تلات أيام", "2027-01-01", "", "متابعة", 0),
    ("متابعة بعد يومين", "2026-12-31", "", "متابعة", 0),
    ("متابعة بعد أسبوع", "2027-01-05", "", "متابعة", 0),
    ("متابعة بعد أسبوعين", "2027-01-12", "", "متابعة", 0),
    ("متابعة بعد شهرين", "2027-02-28", "", "متابعة", 0),
    ("متابعة العميل الأسبوع الجاي", "2027-01-05", "", "متابعة العميل", 0),
    ("متابعة العميل الأسبوع القادم", "2027-01-05", "", "متابعة العميل", 0),
    ("متابعة يوم الخميس الأسبوع الجاي", "2027-01-07", "", "متابعة", 0),
    ("متابعة الخميس الجاي", "2026-12-31", "", "متابعة", 0),
    # «before»: a deadline, and the word leaves the title with its day
    ("تسليم الملف قبل الخميس", "", "2026-12-31", "تسليم الملف", 0),
    ("تسليم الملف قبل يوم 15", "", "2027-01-15", "تسليم الملف", 0),
    ("تسليم الملف قبل 3 يناير", "", "2027-01-03", "تسليم الملف", 0),
    ("تسليم الملف بكره قبل الخميس", "2026-12-30", "2026-12-31", "تسليم الملف", 0),
    # part of the title: nothing is cut, no day, no message
    ("مراجعة 3/4 من الكتاب", "", "", "مراجعة 3/4 من الكتاب", 0),
    ("تصدير فيديو 16/9", "", "", "تصدير فيديو 16/9", 0),
    ("دعم 24/7", "", "", "دعم 24/7", 0),
    ("فيديو يوم 5 من التحدي", "", "", "فيديو يوم 5 من التحدي", 0),
    ("كل يوم 30 دقيقة مشي", "", "", "كل يوم 30 دقيقة مشي", 0),
    ("تمرين كل يوم 15", "", "", "تمرين كل يوم 15", 0),
    ("متابعة بعد 3 أيام من التسليم", "", "", "متابعة بعد 3 أيام من التسليم", 0),
    ("كتابة خطة الأسبوع الجاي", "", "", "كتابة خطة الأسبوع الجاي", 0),
    ("تقرير الشهر القادم", "", "", "تقرير الشهر القادم", 0),
    ("فاتورة 3 ديسمبر", "", "", "فاتورة 3 ديسمبر", 0),
    ("حسابات 3 يناير 2025", "", "", "حسابات 3 يناير 2025", 0),
    ("ملخص الخميس اللي فات", "", "", "ملخص الخميس اللي فات", 0),
    ("راحة قبل الظهر", "", "", "راحة قبل الظهر", 0),
    ("بعد أسبوعين من التجربة", "", "", "بعد أسبوعين من التجربة", 0),
    # from the review: look-alikes stay in the title
    ("راحة بعد يوم طويل", "", "", "راحة بعد يوم طويل", 0),
    ("مقال بعد شهر رمضان", "", "", "مقال بعد شهر رمضان", 0),
    ("متابعة بعد شهر 3", "", "", "متابعة بعد شهر 3", 0),
    ("فيديو عن ثورة 25 يناير", "", "", "فيديو عن ثورة 25 يناير", 0),
    ("مشوار 6 أكتوبر", "", "", "مشوار 6 أكتوبر", 0),
    ("قراءة يوم 20 صفحة", "", "", "قراءة يوم 20 صفحة", 0),
    ("تصوير يوم 100 في التحدي", "", "", "تصوير يوم 100 في التحدي", 0),
    ("محاضرة زوم 3/4", "", "", "محاضرة زوم 3/4", 0),
    ("فاتورة الكهرباء 3 ديسمبر", "", "", "فاتورة الكهرباء 3 ديسمبر", 0),
    ("ملخص ميتنج 20 ديسمبر", "", "", "ملخص ميتنج 20 ديسمبر", 0),
    ("ميتنج الخميس 5-6", "2026-12-31", "", "ميتنج 5-6", 0),
    ("متابعة بعد يوم الخميس", "2026-12-31", "", "متابعة بعد", 0),
    ("كلم خميس الأسبوع الجاي", "2027-01-05", "", "كلم خميس", 0),
    # and more ways to write a date
    ("متابعة بعد أسبوع مع سارة", "2027-01-05", "", "متابعة مع سارة", 0),
    ("تسليم الملف يوم 15/1/27", "2027-01-15", "", "تسليم الملف", 0),
    ("تسليم الملف 2027-01-15", "2027-01-15", "", "تسليم الملف", 0),
    ("تسليم الملف 15-1-2027", "2027-01-15", "", "تسليم الملف", 0),
    ("تسليم الملف الخميس 7/1", "2027-01-07", "", "تسليم الملف", 0),
    ("15 يناير: الفيديو", "2027-01-15", "", "الفيديو", 0),
    ("تسليم الملف (15 يناير)", "2027-01-15", "", "تسليم الملف", 0),
    ("متابعة بعد 15 يوماً", "2027-01-13", "", "متابعة", 0),
    ("تأجيل للأسبوع الجاي", "2027-01-05", "", "تأجيل", 0),
    ("متابعة الجمعة القادمة", "2027-01-01", "", "متابعة", 0),
    ("تسليم الملف قبل الخميس، ضروري", "", "2026-12-31", "تسليم الملف ضروري", 0),
    ("تسليم الملف قبل الخميس بكره", "2026-12-30", "2026-12-31", "تسليم الملف", 0),
    # second review
    ("15 يناير - تسليم الفيديو", "2027-01-15", "", "تسليم الفيديو", 0),
    ("يوم 15 - مراجعة العقد", "2027-01-15", "", "مراجعة العقد", 0),
    ("تسليم الملف قبل الخميس من غير تأخير", "", "2026-12-31", "تسليم الملف من غير تأخير", 0),
    ("تسليم الملف يوم 15 من فضلك", "2027-01-15", "", "تسليم الملف من فضلك", 0),
    ("يوم 15 درس إنجليزي", "2027-01-15", "", "درس إنجليزي", 0),
    ("بعد شهر اتصل بالدكتور", "2027-01-29", "", "اتصل بالدكتور", 0),
    ("بعد يوم كلم أحمد", "2026-12-30", "", "كلم أحمد", 0),
    ("مراجعة نهاية الأسبوع", "", "", "مراجعة نهاية الأسبوع", 0),
    ("امتحان نهاية السنة", "", "", "امتحان نهاية السنة", 0),
    ("مشاهدة ميتنج 2/10", "", "", "مشاهدة ميتنج 2/10", 0),
    ("محاضرة زوم 20/50", "", "", "محاضرة زوم 20/50", 0),
    ("فاتورة 2026-12-15", "", "", "فاتورة 2026-12-15", 0),
    ("مراجعة ٣/٤ الكتاب 20 يناير", "2027-01-20", "", "مراجعة ٣/٤ الكتاب", 0),
    # third review
    ("فيديو يوم 5 من 30", "", "", "فيديو يوم 5 من 30", 0),
    ("راحة بعد يوم مرهق", "", "", "راحة بعد يوم مرهق", 0),
    ("محاضرة زوم 20/50 من الكورس", "", "", "محاضرة زوم 20/50 من الكورس", 0),
    ("معاينة شقة في 6 أكتوبر", "", "", "معاينة شقة في 6 أكتوبر", 0),
    ("توصيل أوردر 6 أكتوبر", "", "", "توصيل أوردر 6 أكتوبر", 0),
    # a range, a day just passed, «this month» after its day: said, and the title stays whole
    ("إجازة من 3 إلى 10 يناير", "", "", "إجازة من 3 إلى 10 يناير", 1),
    ("إجازة من 10 يناير إلى 15 يناير", "", "", "إجازة من 10 يناير إلى 15 يناير", 1),
    ("إجازة من يوم 3 ليوم 5", "", "", "إجازة من يوم 3 ليوم 5", 1),
    ("تسليم الملف 28 ديسمبر", "", "", "تسليم الملف 28 ديسمبر", 1),
    ("تسليم الملف قبل 28 ديسمبر", "", "", "تسليم الملف قبل 28 ديسمبر", 1),
    ("تسليم الملف يوم 15 الشهر ده", "", "", "تسليم الملف يوم 15 الشهر ده", 1),
    ("تجديد الاشتراك السنة القادمة", "", "", "تجديد الاشتراك السنة القادمة", 1),
    ("متابعة بعد يوم 15", "", "", "متابعة بعد يوم 15", 1),
    # a date we cannot place: the words stay and the page says so
    ("تسليم الملف يوم 45", "", "", "تسليم الملف يوم 45", 1),
    ("تسليم الملف 31 فبراير", "", "", "تسليم الملف 31 فبراير", 1),
    ("تسليم الملف يوم 20/13", "", "", "تسليم الملف يوم 20/13", 1),
    ("دفع الإيجار الشهر القادم", "", "", "دفع الإيجار الشهر القادم", 1),
    ("تسليم الملف آخر الشهر", "", "", "تسليم الملف آخر الشهر", 1),
]
MEETS = [
    ("ميتنج مع سارة بعد 10 أيام الساعة 5", "ميتنج مع سارة", "2027-01-08", "17:00"),
    ("ميتنج مع سارة الأسبوع الجاي الساعة 5", "ميتنج مع سارة", "2027-01-05", "17:00"),
    ("ميتنج مع سارة يوم 15 الساعة 5", "ميتنج مع سارة", "2027-01-15", "17:00"),
    ("ميتنج مع سارة يوم 3 يناير الساعة 5", "ميتنج مع سارة", "2027-01-03", "17:00"),
    ("ميتنج مع سارة 3/1/2027 الساعة 5", "ميتنج مع سارة", "2027-01-03", "17:00"),
    ("ميتنج مع سارة الخميس الجاي الساعة 5", "ميتنج مع سارة", "2026-12-31", "17:00"),
    ("ميتنج عن خطة الشهر القادم بكره الساعة 5", "ميتنج عن خطة الشهر القادم", "2026-12-30", "17:00"),
    ("ميتنج مع سارة 15/1/27 الساعة 5", "ميتنج مع سارة", "2027-01-15", "17:00"),
    ("ميتنج مع سارة 10-1 الساعة 5", "ميتنج مع سارة", "2027-01-10", "17:00"),
    ("مقابلة مع خميس 3 يناير الساعة 5", "مقابلة مع خميس", "2027-01-03", "17:00"),
    ("ميتنج مع حد الأسبوع الجاي الساعة 5", "ميتنج مع حد", "2027-01-05", "17:00"),
]
with page(1000, 800) as pg:
    for typed, day, due, title, told in CASES:
        got = pg.evaluate(READ, typed)
        ok(got == [day, due, title, bool(told)], f"«{typed}» (got {got})")
    for typed, title, day, time in MEETS:
        got = pg.evaluate("s=>parseMeet(s," + NOW + ")", typed)
        ok(got == {"title": title, "date": day, "time": time}, f"«{typed}» (got {got})")
    # 6 October is a city too, and a date when nothing says it is a place
    ok(pg.evaluate("qaDates('تسليم الملف 6 أكتوبر',new Date(2027,8,10,12)).day") == "2027-10-06", "6 October is a date")
    ok(pg.evaluate("parseMeet('اجتماع 6 أكتوبر الساعة 5',new Date(2027,8,10,12)).date") == "2027-10-06", "in a meeting too")
    # numbers of a date that stays in the title are not the hour
    for typed in ("ملخص ميتنج 20 ديسمبر", "مكالمة عن فاتورة 3 ديسمبر", "محاضرة زوم 3/4", "ميتنج الخميس 3 - 4", "ميتنج يوم 5 من التحدي"):
        got = pg.evaluate("s=>parseMeet(s," + NOW + ")", typed)
        ok(got["partial"] and got["title"] == typed.replace(" الخميس", ""), f"«{typed}»: no hour is read (got {got})")
    for typed, day in (("ميتنج 16/9 الساعة 5", "2027-09-16"), ("ميتنج 3 يناير - الساعة 5", "2027-01-03"), ("ميتنج 5/1 7", "2027-01-05")):
        got = pg.evaluate("s=>parseMeet(s,new Date(2026,11,29,12,0))", typed)
        ok(got and got["date"] == day and got["time"] and got["title"] in ("ميتنج", "اجتماع"), f"«{typed}» (got {got})")
    for typed in ("ميتنج مع سارة 31 فبراير الساعة 5", "ميتنج مع سارة آخر الشهر الساعة 5", "ميتنج 30/13 الساعة 5",
                  "ميتنج 3 يناير 2025 الساعة 5", "ميتنج 28 ديسمبر الساعة 5"):
        ok(pg.evaluate("s=>parseMeet(s," + NOW + ")", typed) is None, f"«{typed}»: no meeting on a guessed day")

    find = "t=>{const x=tasks.find(k=>k.title===t);return x?[x.planDate||'',x.due||'']:null}"
    def add(text, title):
        pg.fill("#qa-title", text); pg.press("#qa-title", "Enter")
        until(pg, f"tasks.some(x=>x.title==={title!r})")
        return pg.evaluate(find, title)
    d = lambda n: pg.evaluate(f"plusDays({n})")
    pg.evaluate("window.open=()=>null")
    # today's box, the whole way
    pg.fill("#qa-title", "مكالمة المورد آخر الشهر الساعة 5")
    ok(pg.is_visible("#qa-meet") and "لم نفهم" in pg.inner_text("#qa-meet"), "the box says the date was not read")
    ok(pg.inner_text("#qa-daylbl") == pg.evaluate("dayLabel('')"), "and the day button shows no day")
    ok(add("مكالمة المورد آخر الشهر الساعة 5", "مكالمة المورد آخر الشهر الساعة 5") == ["", ""], "saved as typed, not on today")
    ok("لم نفهم" in pg.inner_text("#toast"), "the message says it too: " + pg.inner_text("#toast"))
    ok(pg.evaluate("meetings.length") == 0, "and no meeting is made")
    ok(add("متابعة بعد 10 أيام", "متابعة") == [d(10), ""], "a task ten days from now is on that day")
    ok(not pg.is_visible("#qa-meet"), "no line is left under the box")
    pg.fill("#qa-title", "تسليم العرض قبل بكره")
    ok("الموعد النهائي" in pg.inner_text("#qa-meet"), "the deadline shows while typing")
    ok(add("تسليم العرض قبل بكره", "تسليم العرض") == [d(0), d(1)], "«before»: the deadline is saved, the day stays the box's")
    ok("الموعد النهائي" in pg.inner_text("#toast"), "and the message says the deadline: " + pg.inner_text("#toast"))
    # a day picked by hand is kept when the words are not read
    pg.evaluate("qaDaySel=plusDays(2)")
    pg.evaluate("qaPicked=true")
    ok(add("دفع الاشتراك آخر الشهر", "دفع الاشتراك آخر الشهر") == [d(2), ""], "a picked day is kept")

with page(1000, 800) as pg:
    pg.evaluate("window.open=()=>null")
    # today picked by hand, as the line under the box asks
    pg.fill("#qa-title", "دفع الإيجار آخر الشهر")
    pg.click("#qa-daybtn"); pg.click("[data-qaday] >> nth=0")
    ok("اليوم الذي اخترته" in pg.inner_text("#qa-meet"), "the line follows the picked day: " + pg.inner_text("#qa-meet"))
    pg.press("#qa-title", "Enter"); until(pg, "tasks.some(x=>x.title==='دفع الإيجار آخر الشهر')")
    ok(pg.evaluate("tasks.find(x=>x.title==='دفع الإيجار آخر الشهر').planDate===today()"), "today picked by hand is kept")
    # typed key by key, the meeting's date field follows the words
    pg.click("#qa-title"); pg.keyboard.type("ميتنج مع سارة بعد أسبوع")
    ok(pg.input_value("#qm-date") == pg.evaluate("plusDays(7)"), "the date field follows what is typed: " + pg.input_value("#qm-date"))
    pg.fill("#qm-time", "17:00"); pg.press("#qm-time", "Enter")
    ok(until(pg, "meetings.some(m=>m.title==='ميتنج مع سارة'&&m.date===plusDays(7)&&m.time==='17:00')"), "and the meeting is on that day")
    # a picked date is not used behind a deadline, and comes back when the words are corrected
    pg.fill("#qa-title", "ميتنج مع هدى"); pg.fill("#qm-date", pg.evaluate("plusDays(12)")); pg.fill("#qm-time", "17:00")
    pg.fill("#qa-title", "ميتنج مع هدى آخر الشهر"); pg.fill("#qa-title", "ميتنج مع هدى")
    ok(pg.input_value("#qm-time") == "17:00" and pg.input_value("#qm-date") == pg.evaluate("plusDays(12)"), "the picked day and time are still there")
    pg.fill("#qa-title", "ميتنج مع هدى قبل بكره"); pg.press("#qa-title", "Enter")
    until(pg, "tasks.some(x=>x.title==='ميتنج مع هدى')")
    ok(pg.evaluate("(()=>{const t=tasks.find(x=>x.title==='ميتنج مع هدى');return !!t&&t.planDate===today()&&t.due===plusDays(1)})()"), "a deadline makes it a task, on the day shown")

with page(390, 844) as pg:
    pg.click("#tabs [data-quickadd]")
    pg.fill("#cap-title", "تسليم الملف يوم 45")
    ok("لم نفهم" in pg.inner_text("#cap") and pg.inner_text("#cap-daylbl") == "بدون يوم", "the sheet says it too")
    pg.press("#cap-title", "Enter"); until(pg, "tasks.some(x=>x.title==='تسليم الملف يوم 45')")
    ok(pg.evaluate("tasks.find(x=>x.title==='تسليم الملف يوم 45').planDate") == "", "saved without a day")
    ok("بدون يوم" in pg.inner_text("#cap-done"), "status: " + pg.inner_text("#cap-done"))
    pg.fill("#cap-title", "دفع الإيجار آخر الشهر"); pg.click("#cap-day"); pg.click('#cap-opts [data-capday] >> nth=0')
    pg.press("#cap-title", "Enter"); until(pg, "tasks.some(x=>x.title==='دفع الإيجار آخر الشهر')")
    ok(pg.evaluate("tasks.find(x=>x.title==='دفع الإيجار آخر الشهر').planDate===today()"), "today picked by hand in the sheet is kept")
    pg.fill("#cap-title", "تسليم العرض قبل بكره")
    ok("الموعد النهائي" in pg.inner_text("#cap-meet"), "the sheet shows the deadline")
    pg.press("#cap-title", "Enter"); until(pg, "tasks.some(x=>x.title==='تسليم العرض')")
    ok(pg.evaluate("tasks.find(x=>x.title==='تسليم العرض').due===plusDays(1)"), "the sheet saves the deadline")
    pg.fill("#cap-title", "مهمة عادية")
    ok(not pg.is_visible("#cap-meet"), "the line goes away with the words")
    pg.click('#cap [data-capkind="idea"]'); pg.fill("#cap-title", "فكرة يوم 45")
    ok(not pg.is_visible("#cap-meet"), "an idea is never read for a date")
done()
