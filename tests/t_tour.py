from harness import page, ok, done
# 1 Nov: the first-run tour (phone: bottom bar; laptop: side menu)
def steps(pg):
    seen = []
    for _ in range(14):
        if not pg.locator("#tour").count(): break
        seen.append((pg.inner_text("#tour-t"), pg.inner_text("#tour-n")))
        if "يلا نبدأ" in pg.inner_text(".tour-next"): break
        pg.click(".tour-next"); pg.wait_for_timeout(60)
    return seen

with page(390, 844, "light") as pg:
    pg.evaluate("window.__done=0;startTour({onDone:()=>{window.__done++}})"); pg.wait_for_timeout(300)
    ok(pg.is_visible("#tour .tour-card") and "أهلاً" in pg.inner_text("#tour-t"), "phone: the tour opens with a welcome card")
    ok(pg.is_hidden(".tour-prev"), "no «رجوع» on the first step")
    pg.screenshot(path="tour_p0.png")
    pg.click(".tour-next"); pg.wait_for_timeout(150)
    ok("اكتب" in pg.inner_text("#tour-t"), "step 2 is the quick box: " + pg.inner_text("#tour-t"))
    r = pg.evaluate("(()=>{const h=document.querySelector('#tour .tour-hole').getBoundingClientRect(),t=document.querySelector('#qa-title').getBoundingClientRect();return h.left<=t.left&&h.right>=t.right&&h.top<=t.top&&h.bottom>=t.bottom})()")
    ok(r, "the lit area covers the quick box")
    pg.screenshot(path="tour_p1.png")
    pg.click(".tour-next"); pg.wait_for_timeout(150); pg.screenshot(path="tour_p2.png")
    pg.click(".tour-prev"); pg.wait_for_timeout(100)
    ok("اكتب" in pg.inner_text("#tour-t"), "«رجوع» goes back one step")
    pg.click(".tour-next"); pg.click(".tour-next"); pg.wait_for_timeout(150)
    card = pg.evaluate("(()=>{const c=document.querySelector('#tour .tour-card').getBoundingClientRect();return [c.left>=0,c.right<=innerWidth,c.top>=0,c.bottom<=innerHeight]})()")
    ok(all(card), "the card stays inside the screen on every step I looked at: " + str(card))
    pg.screenshot(path="tour_p3.png")
    names = []
    while pg.locator("#tour").count():
        names.append(pg.inner_text("#tour-t"))
        c = pg.evaluate("(()=>{const c=document.querySelector('#tour .tour-card').getBoundingClientRect();return c.left>=0&&c.right<=innerWidth&&c.top>=0&&c.bottom<=innerHeight})()")
        ok(c, "card inside the screen: " + names[-1])
        if "يلا نبدأ" in pg.inner_text(".tour-next"): pg.screenshot(path="tour_pEnd.png"); break
        pg.click(".tour-next"); pg.wait_for_timeout(80)
    ok(any("المزيد" in n for n in names) and any("النقط" in n for n in names) and any("المساعد" in n for n in names), "phone steps include المزيد, ⋯ and the assistant: " + str(names))
    pg.click(".tour-next"); pg.wait_for_timeout(150)
    ok(pg.locator("#tour").count() == 0 and pg.evaluate("window.__done") == 1, "finishing closes the tour and calls onDone once")
    # skip and Escape
    pg.evaluate("startTour({onDone:()=>{window.__done++}})"); pg.wait_for_timeout(150); pg.click(".tour-skip"); pg.wait_for_timeout(100)
    ok(pg.locator("#tour").count() == 0 and pg.evaluate("window.__done") == 2, "«تخطّي» closes it")
    pg.evaluate("startTour()"); pg.wait_for_timeout(150); pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
    ok(pg.locator("#tour").count() == 0, "Escape closes it")
    # the dimmed page cannot be clicked through
    n0 = pg.evaluate("tasks.filter(t=>t.status==='done').length")
    pg.evaluate("startTour()"); pg.wait_for_timeout(150)
    pg.mouse.click(300, 300); pg.wait_for_timeout(100)
    ok(pg.evaluate("tasks.filter(t=>t.status==='done').length") == n0 and pg.locator("#tour").count() == 1, "clicks on the dimmed page do nothing")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
    # settings button
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(300)
    ok(pg.locator("[data-tour]").count() >= 1, "Settings has «شوف الجولة التعريفية»")
    pg.evaluate("document.querySelector('[data-tour]').click()"); pg.wait_for_timeout(300)
    ok(pg.is_visible("#tour") and pg.evaluate("view") == "today", "the settings button starts the tour on «النهارده»")
    pg.keyboard.press("Escape")

with page(1366, 800, "light") as pg:
    pg.evaluate("startTour()"); pg.wait_for_timeout(250)
    names = []
    while pg.locator("#tour").count():
        names.append(pg.inner_text("#tour-t"))
        c = pg.evaluate("(()=>{const c=document.querySelector('#tour .tour-card').getBoundingClientRect();return c.left>=0&&c.right<=innerWidth&&c.top>=0&&c.bottom<=innerHeight})()")
        ok(c, "laptop: card inside the screen: " + names[-1])
        if len(names) == 4: pg.screenshot(path="tour_d3.png")
        if "يلا نبدأ" in pg.inner_text(".tour-next"): break
        pg.click(".tour-next"); pg.wait_for_timeout(80)
    ok(not any("النقط" in n for n in names) and any(n=="الملاحظات" for n in names), "laptop: the side menu steps, no ⋯ step: " + str(names))
    pg.keyboard.press("Escape")
done()
