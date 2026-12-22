from harness import *
# 22 Dec (#101): the quick box understands the simple Arabic day words («غداً», «اليوم»…) next to the Egyptian ones,
# so the interface can start using them. The word sets the day and leaves the title; look-alikes stay in the title.
with page(1000,800) as pg:
    d=lambda n: pg.evaluate(f"plusDays({n})")
    day={"":None,"0":d(0),"1":d(1),"2":d(2)}
    cases=[  # typed, expected day, expected title
        ("تسليم فيديو غداً","1","تسليم فيديو"),("تسليم فيديو غدًا","1","تسليم فيديو"),("تسليم فيديو غدا","1","تسليم فيديو"),
        ("تسليم فيديو يوم غد","1","تسليم فيديو"),("غداً تسليم فيديو","1","تسليم فيديو"),
        ("تسليم فيديو بعد غد","2","تسليم فيديو"),("تسليم فيديو بعد الغد","2","تسليم فيديو"),
        ("تسليم فيديو اليوم","0","تسليم فيديو"),("اليوم تسليم فيديو","0","تسليم فيديو"),
        ("تسليم فيديو بكره","1","تسليم فيديو"),("تسليم فيديو بعد بكره","2","تسليم فيديو"),("تسليم فيديو النهارده","0","تسليم فيديو"),
        # not a day: nothing is cut and no day is set
        ("غدا مع سارة","","غدا مع سارة"),("تحضير الغداء","","تحضير الغداء"),("مونتاج فيديو اليوم الوطني","","مونتاج فيديو اليوم الوطني"),
        ("اليوم الوطني","","اليوم الوطني"),("تسليم فيديو آخر اليوم","","تسليم فيديو آخر اليوم"),("ساعتين مذاكرة في اليوم","","ساعتين مذاكرة في اليوم")]
    for typed,want,title in cases:
        got=pg.evaluate("s=>qaParseDay(s)",typed)
        ok(got==[day[want],title],f"«{typed}» → {want or 'no day'} · {title}  (got {got})")
    # the whole way: the button shows the day while typing, Enter saves it, «!» still works
    pg.fill("#qa-title","مراجعة العقد غداً !")
    pg.wait_for_function("document.querySelector('#qa-daybtn').classList.contains('auto')",timeout=3000)
    ok(pg.inner_text("#qa-daylbl")==pg.evaluate("dayLabel(plusDays(1))"),"the day button shows tomorrow while typing")
    pg.press("#qa-title","Enter"); pg.wait_for_function("tasks.some(x=>x.title==='مراجعة العقد')",timeout=5000)
    t=pg.evaluate("tasks.find(x=>x.title==='مراجعة العقد')")
    ok(t["planDate"]==d(1) and t["pri"]=="red","saved for tomorrow, red, without the word in the title")
done()
