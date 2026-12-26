# 26 Dec, from the full review of the writing box (47_md_editor.js): the closed notebook, a slow or broken editor file, a word being composed,
# the keyboard, and a real touch screen.
import sys
from harness import *
from md_kit import *
import journal_kit as jk

PUT = "([i,t,n])=>{const b=document.getElementById(i);b.focus();b.value=t;b.setSelectionRange(n,n)}"
put = lambda pg, i, t, n: pg.evaluate(PUT, [i, t, n])
at = lambda pg, i: pg.evaluate("i=>document.getElementById(i).selectionStart", i)


def closed_notebook():
    """a notebook that moved to an account takes no words, in a box drawn after the mark too"""
    with page(1280, 900) as pg:
        pg.tab("journal"); ready(pg, "j-text")
        pg.evaluate("()=>{db.moved=true;movedOn=()=>true;movedPaint()}")
        pg.evaluate("jGo(daysAgo(2))"); ready(pg, "j-text"); pg.evaluate("toast('x')")
        pg.click(ED("j-text")); pg.keyboard.type("ضايع")
        ok(value(pg, "j-text") == "", f"closed notebook: another day takes no words: {value(pg, 'j-text')!r}")
        ok("انتقل" in pg.inner_text("#toast"), "closed notebook: a tap says why")
        ok(not pg.locator(".mdx-box .md-bar").is_visible(), "closed notebook: no buttons that do nothing")
        pg.evaluate("()=>{notes=[{id:'q1',title:'t',text:'كلام',createdAt:1}];notesMode='notes';render();kOpen('q1')}"); ready(pg, "km-text")
        pg.click(ED("km-text")); pg.keyboard.type("ضايع"); ok(value(pg, "km-text") == "كلام", "closed notebook: a note takes no words")


def keys():
    with page(1280, 900) as pg:
        pg.tab("journal"); ready(pg, "j-text"); pg.click(ED("j-text"))
        two = "- أول\n- تاني"; put(pg, "j-text", two, two.index("تاني"))
        pg.keyboard.press("Home"); pg.keyboard.press("Home"); ok(at(pg, "j-text") == two.index("تاني"), f"Home stays in its line: {at(pg, 'j-text')}")
        pg.keyboard.press("ArrowRight"); ok(at(pg, "j-text") == two.index("\n"), "an arrow back from the first word goes to the line above")
        pg.evaluate("([t])=>{const b=document.getElementById('j-text');b.value=t;b.setSelectionRange(2,5)}", ["**كلم**"])
        pg.keyboard.press("ControlOrMeta+i"); ok(value(pg, "j-text") == "***كلم***", f"italic on bold words keeps the bold: {value(pg, 'j-text')!r}")
        pg.keyboard.press("ControlOrMeta+i"); ok(value(pg, "j-text") == "**كلم**", f"and comes off alone: {value(pg, 'j-text')!r}")
        num = "1. أول\n2. تاني"; put(pg, "j-text", num, len(num)); pg.keyboard.press("Tab")
        ok("--d:1" in (pg.locator(ED("j-text") + " .cm-line").nth(1).get_attribute("style") or "").replace(" ", ""), f"Tab moves a numbered line in: {value(pg, 'j-text')!r}")
        pg.keyboard.press("Shift+Tab"); ok(value(pg, "j-text") == num, "Shift+Tab takes it back")
        pg.keyboard.press("Shift+Tab"); ok(not here(pg, "j-text") or pg.evaluate("!document.activeElement.classList.contains('cm-content')"), "at the edge Shift+Tab leaves the text")
        box = "- [ ] مهمة"; put(pg, "j-text", box, len(box)); pg.keyboard.press("Alt+Enter"); ok(value(pg, "j-text") == "- [x] مهمة", f"Alt+Enter ticks the line's box: {value(pg, 'j-text')!r}")
        ok(pg.locator(".md-tick").get_attribute("aria-label") == "مهمة", "a box is read with its own words")
        link = "شوف https://example.com/a هنا"; put(pg, "j-text", link, 8); pg.evaluate("window.open=u=>{window.went=u}"); pg.keyboard.press("Alt+Enter")
        ok(pg.evaluate("window.went") == "https://example.com/a" and value(pg, "j-text") == link, "Alt+Enter opens the link at the cursor")


def composing():
    """a word that starts right after another one: the end of the first is not the end of the second"""
    with page(1280, 900) as pg:
        jk.start(pg); ready(pg, "j-text"); pg.click(ED("j-text"))
        ev = lambda n: f"document.querySelector('.mdx-box .cm-content').dispatchEvent(new CompositionEvent('{n}',{{bubbles:true}}));"
        pg.evaluate("()=>{" + ev("compositionstart") + "}"); ok(pg.evaluate("jComposing"), "composing in the editor is known to the page")
        pg.evaluate("()=>{" + ev("compositionend") + ev("compositionstart") + "}")
        pg.evaluate("async([d,t])=>{await jCol.doc(d).update({text:t})}", [jk.T, "من الموبايل\n" + jk.OLD]); pg.wait_for_timeout(400)
        ok(pg.evaluate("jComposing") and value(pg, "j-text") == jk.OLD, "the second word is not cut by the end of the first")
        pg.evaluate("()=>{" + ev("compositionend") + "}"); ok(until(pg, "/الموبايل/.test(document.getElementById('j-text').value)"), "caught up when it is finished")


def slow_or_broken():
    with page(1280, 900) as pg:   # the file arrives in the middle of a word
        held = []; pg.context.route("**/vendor/codemirror-*/**", lambda r: held.append(r)); pg.reload(); pg.wait_for_timeout(900)
        pg.tab("journal"); pg.click("#j-text"); pg.keyboard.type("أول"); ok(pg.locator(".mdx-box").count() == 0 and until(pg, "!!mdAsked"), "slow file: the plain box is there first")
        held[0].fallback(); ready(pg, "j-text"); pg.keyboard.type(" تاني")
        ok(value(pg, "j-text") == "أول تاني" and here(pg, "j-text"), f"slow file: typing goes on in the same place: {value(pg, 'j-text')!r}")
        ok(until(pg, "(journal[jDay]||{}).text==='أول تاني'", 5000), "slow file: and it is saved")
    with page(1280, 900) as pg:   # the editor cannot be built
        pg.evaluate("()=>{mdNew=()=>{throw new Error('x')}}")
        pg.evaluate("()=>{notes=[{id:'q1',title:'t',text:'**كلام**',createdAt:1}]}"); pg.tab("journal"); until(pg, "(document.querySelector('#j-text')||{}).mdBad")
        ok(pg.locator("#j-text.md-src").count() == 0 and pg.locator(".mdx-box").count() == 0, "broken editor: the plain box is left as it was")
        pg.click("#j-text"); pg.keyboard.type("كلام"); ok(until(pg, "/كلام/.test((journal[jDay]||{}).text||'')", 5000), "broken editor: and saves")
        pg.evaluate("()=>{notesMode='notes';render();kOpen('q1')}"); ok(pg.locator("#kmodal").is_visible(), "broken editor: a note still opens")


def opens_at_the_top():
    with page(1280, 900) as pg:
        pg.tab("notes"); until(pg, "!!mdCm"); pg.evaluate("t=>{notes=[{id:'q1',title:'t',text:t,createdAt:1}];render();kOpen('q1')}", "## أول\n" + "سطر\n" * 150); ready(pg, "km-text"); pg.wait_for_timeout(300)
        ok(pg.evaluate("document.querySelector('.mdx-box[data-md=km-text] .cm-scroller').scrollTop+document.querySelector('.mdx-box[data-md=km-text]').scrollTop") == 0 and pg.locator(ED("km-text") + " .md-h2").is_visible(), "a long formatted note opens at its start")


def odd_texts():
    """texts that the look must not break on"""
    with page(1280, 900) as pg:
        pg.tab("journal"); ready(pg, "j-text")
        for t in ('[a](https://x.com\n"title") بعد', "[a](\nhttps://x.com) بعد"):
            pg.evaluate("document.activeElement.blur()"); pg.evaluate("t=>{document.getElementById('j-text').value=t}", t); pg.evaluate("render()")
            ok(pg.locator(ED("j-text")).count() == 1 and value(pg, "j-text") == t and "بعد" in "".join(seen(pg, "j-text")), f"a link over two lines is only text: {t!r}")
        pg.evaluate("document.getElementById('j-text').value='شوف https://example.com/a، وبعدها'")
        ok(until(pg, "(document.querySelector('.md-a')||{dataset:{}}).dataset.href==='https://example.com/a'"), "Arabic punctuation is not part of a link")
        put(pg, "j-text", "1. بند", 1); ok(at(pg, "j-text") == 1, "a number in a list can be corrected")
        pg.evaluate("()=>{const b=document.getElementById('j-text');b.maxLength=10;b.value='12345678';b.setSelectionRange(8,8)}")
        pg.evaluate("document.querySelector('.mdx-box .cm-content').focus()"); pg.keyboard.insert_text("abcd")
        ok(value(pg, "j-text") == "12345678ab", f"over the limit: what fits goes in: {value(pg, 'j-text')!r}")


def finger():
    """a phone's touch screen, not a narrow window"""
    from playwright.sync_api import Browser
    new = Browser.new_context
    Browser.new_context = lambda self, **k: new(self, **{**k, "has_touch": True, "is_mobile": True})
    try:
        with page(390, 844) as pg:
            pg.tab("notes"); pg.click("[data-kcopen=text]"); ready(pg, "n-text")
            ok(pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.mdx-box .cm-content')).fontSize)") >= 16, "finger: no zoom on an iPhone, the letters are 16px or more")
            s = pg.evaluate("[...document.querySelectorAll('.mdx-box [data-mdb]')].map(b=>{const r=b.getBoundingClientRect();return Math.min(r.width,r.height)})")
            ok(len(s) == 7 and min(s) >= 44, f"finger: the buttons are 44px: {s}")
            pg.evaluate("()=>{const b=document.getElementById('n-text');b.value='- [ ] مهمة\\nسطر';b.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.locator(".md-tick").tap()
            ok(value(pg, "n-text").startswith("- [x]"), "finger: a touch ticks a box")
            pg.evaluate("()=>{notes=[{id:'q1',title:'t',text:'**كلام**',createdAt:1}];kOpen('q1')}"); ready(pg, "km-text")
            ok(not here(pg, "km-text"), "finger: a formatted note opens to be read, the keyboard waits")
    finally:
        Browser.new_context = new


ALL = [closed_notebook, keys, composing, slow_or_broken, opens_at_the_top, odd_texts, finger]
for f in ALL:
    if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
        f()
done()
