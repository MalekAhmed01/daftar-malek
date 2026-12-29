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
]
with page(1000, 800) as pg:
    for typed, day, due, title, told in CASES:
        got = pg.evaluate(READ, typed)
        ok(got == [day, due, title, bool(told)], f"«{typed}» (got {got})")
    for typed, title, day, time in MEETS:
        got = pg.evaluate("s=>parseMeet(s," + NOW + ")", typed)
        ok(got == {"title": title, "date": day, "time": time}, f"«{typed}» (got {got})")
    for typed in ("ميتنج مع سارة 31 فبراير الساعة 5", "ميتنج مع سارة آخر الشهر الساعة 5"):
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
    ok(add("دفع الاشتراك آخر الشهر", "دفع الاشتراك آخر الشهر") == [d(2), ""], "a picked day is kept")

with page(390, 844) as pg:
    pg.click("#tabs [data-quickadd]")
    pg.fill("#cap-title", "تسليم الملف يوم 45")
    ok("لم نفهم" in pg.inner_text("#cap") and pg.inner_text("#cap-daylbl") == "بدون يوم", "the sheet says it too")
    pg.press("#cap-title", "Enter"); until(pg, "tasks.some(x=>x.title==='تسليم الملف يوم 45')")
    ok(pg.evaluate("tasks.find(x=>x.title==='تسليم الملف يوم 45').planDate") == "", "saved without a day")
    ok("بدون يوم" in pg.inner_text("#cap-done"), "status: " + pg.inner_text("#cap-done"))
    pg.fill("#cap-title", "تسليم العرض قبل بكره")
    ok("الموعد النهائي" in pg.inner_text("#cap-meet"), "the sheet shows the deadline")
    pg.press("#cap-title", "Enter"); until(pg, "tasks.some(x=>x.title==='تسليم العرض')")
    ok(pg.evaluate("tasks.find(x=>x.title==='تسليم العرض').due===plusDays(1)"), "the sheet saves the deadline")
    pg.fill("#cap-title", "مهمة عادية")
    ok(not pg.is_visible("#cap-meet"), "the line goes away with the words")
    pg.click('#cap [data-capkind="idea"]'); pg.fill("#cap-title", "فكرة يوم 45")
    ok(not pg.is_visible("#cap-meet"), "an idea is never read for a date")
done()
