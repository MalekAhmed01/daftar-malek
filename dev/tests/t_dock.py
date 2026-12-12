from harness import page, ok, done
# 1 Nov: the side panel is a summary when no task is open, and the details can be a pop-up instead
with page(1440, 900, "light") as pg:
    pg.tab("today"); pg.wait_for_timeout(400)
    ok(pg.is_visible("#dock-empty .ds") and "ملخص النهارده" in pg.inner_text("#dock-empty"), "laptop: the side panel shows the day's summary, not an empty placeholder")
    ok(pg.get_attribute("#dock-empty", "aria-hidden") is None, "the summary is not hidden from screen readers")
    ok(pg.locator("#dock-empty .ds-prog").count() == 0 and pg.locator("#dock-empty textarea").count() == 1, "it has the idea box and no repeated progress card (review 2)")
    pg.screenshot(path="dock_summary.png")
    # a row opens the task in the same panel; closing brings the summary back
    n = pg.locator("#dock-empty .ds-row[data-edit]").count()
    if n:
        pg.click("#dock-empty .ds-row[data-edit]"); pg.wait_for_timeout(300)
        ok(pg.is_visible("#overlay .editor"), "a deadline row opens that task in the panel")
        pg.screenshot(path="dock_task.png")
        pg.evaluate("document.querySelector('#overlay [data-close], #overlay #ed-cancel, #overlay .ed-back')?.click()"); pg.wait_for_timeout(300)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    # the idea box saves a note, keeps what you type while the page redraws
    pg.fill("#ds-idea", "فكرة تجربة: فيديو عن الألوان"); pg.evaluate("render()"); pg.wait_for_timeout(200)
    ok(pg.input_value("#ds-idea") == "فكرة تجربة: فيديو عن الألوان", "a redraw does not wipe what you were typing")
    c0 = pg.evaluate("notes.length")
    pg.press("#ds-idea", "Enter"); pg.wait_for_timeout(1500)
    ok(pg.evaluate("notes.length") == c0 + 1 and pg.evaluate("notes.some(n=>n.text.startsWith('فكرة تجربة'))"), "Enter saves the idea as a note")
    ok(pg.evaluate("notes.some(n=>String(n.text).includes('فكرة تجربة'))") and pg.input_value("#ds-idea") == "", "the idea is saved as a note and the box is empty again")
    pg.fill("#ds-idea", "سطر"); pg.press("#ds-idea", "Shift+Enter"); pg.wait_for_timeout(100)
    ok(pg.evaluate("notes.length") == c0 + 1, "Shift+Enter does not save")
    pg.fill("#ds-idea", "")
    # pop-up mode
    ok(not pg.is_visible("#dock-tgl"), "laptop: the switch lives in الإعدادات only (review 2)")
    pg.evaluate("document.getElementById('dock-tgl').click()"); pg.wait_for_timeout(300)
    ok(not pg.evaluate("document.body.classList.contains('dock-on')") and pg.evaluate("detailMode") == "popup", "pop-up mode: no side panel, choice kept")
    ok(not pg.is_visible("#dock-empty"), "pop-up mode: the summary is gone")
    t = pg.locator("#view .task [data-edit]").first
    pg.evaluate("document.querySelector('#view .task [data-edit]').click()"); pg.wait_for_timeout(300)
    r = pg.evaluate("(()=>{const o=document.querySelector('#overlay'),e=document.querySelector('#overlay .editor').getBoundingClientRect();return [!o.hidden,e.width<700,e.left>100]})()")
    ok(all(r), "pop-up mode: the task opens in a centred window: " + str(r))
    pg.screenshot(path="dock_popup.png")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.reload(); pg.wait_for_timeout(900)
    ok(not pg.evaluate("document.body.classList.contains('dock-on')"), "the choice survives a reload")
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(700)
    ok(pg.locator("#dock-sel").count() == 1 and pg.input_value("#dock-sel") == "popup", "Settings shows the choice")
    pg.select_option("#dock-sel", "side"); pg.wait_for_timeout(200); pg.tab("today"); pg.wait_for_timeout(300)
    ok(pg.evaluate("document.body.classList.contains('dock-on')") and pg.is_visible("#dock-empty .ds"), "back to the side panel from Settings")
with page(1100, 800, "light") as pg:
    pg.tab("today"); pg.wait_for_timeout(300)
    ok(not pg.is_visible("#dock-tgl") and not pg.evaluate("document.body.classList.contains('dock-on')"), "narrow laptop: no panel and no switch")
with page(390, 844, "light") as pg:
    pg.tab("today"); pg.wait_for_timeout(300)
    ok(not pg.is_visible("#dock-tgl"), "phone: no switch")
done()
