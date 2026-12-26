# 26 Dec: notes and the journal are written as in Obsidian: the text stays Markdown, its look shows while typing, and the signs show only where
# the cursor is. The <textarea> stays in the page as the box that everything else reads and saves (47_md_editor.js).
from harness import *
from md_kit import *
import journal_kit as jk

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(1280, 900, **kw) as pg:   # the journal
        pg.tab("journal"); ok(ready(pg, "j-text"), "the journal has the new box"); look(pg, "j-text"); typing(pg, "j-text")
        pg.keyboard.press(TO_END); pg.keyboard.type(" وكمان"); ok(until(pg, "!jSaveT&&/وكمان/.test((journal[jDay]||{}).text||'')", 6000), "what is typed is saved by itself")
        t = value(pg, "j-text"); pg.evaluate("render()"); ok(value(pg, "j-text") == t and here(pg, "j-text"), "a redraw keeps the words and the cursor")
        pg.keyboard.type("!"); ok(value(pg, "j-text") == t + "!", f"and the next letter goes where the last one did: {value(pg, 'j-text')!r}")
        pg.keyboard.press("ControlOrMeta+z"); ok(value(pg, "j-text") != t + "!", "undo works after a redraw")
        today = pg.evaluate("jDay"); pg.keyboard.press("Alt+ArrowRight"); pg.wait_for_timeout(300)
        ok(pg.evaluate("jDay") < today and value(pg, "j-text") == "", "Alt+arrow opens the day before, with its own text")
        pg.click(ED("j-text")); pg.keyboard.press("ControlOrMeta+z"); ok(value(pg, "j-text") == "", "undo does not bring another day's words here")

with page(1280, 900) as pg:   # another device (a word being composed: t_md_states.py)
    jk.start(pg); ready(pg, "j-text"); pg.click(ED("j-text")); pg.evaluate("document.getElementById('j-text').setSelectionRange(3,3)")
    pg.evaluate("async([d,t])=>{await jCol.doc(d).update({text:t})}", [jk.T, "من الموبايل\n" + jk.OLD]); until(pg, "/الموبايل/.test(document.getElementById('j-text').value)")
    ok(seen(pg, "j-text")[0] == "من الموبايل" and value(pg, "j-text") == "من الموبايل\n" + jk.OLD, "a line from another device shows in the box")
    ok(pg.evaluate("document.getElementById('j-text').selectionStart") == 3 + len("من الموبايل\n"), "and the cursor stays in its line")
    pg.keyboard.press("ControlOrMeta+z"); ok("من الموبايل" in value(pg, "j-text"), "undo does not take out what another device wrote")

with page(390, 844) as pg:   # a phone
    pg.tab("journal"); ready(pg, "j-text"); ok(pg.evaluate("document.documentElement.scrollWidth<=390"), "phone: nothing wider than the screen")
    pg.click(ED("j-text")); pg.keyboard.type("كلمة " * 60); ok(pg.evaluate("document.documentElement.scrollWidth<=390"), "phone: long lines wrap")

with page(1280, 900) as pg:   # the file did not arrive: the plain box still works
    pg.context.route("**/vendor/codemirror-*/**", lambda r: r.abort()); pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(900)
    pg.tab("journal"); pg.wait_for_timeout(500); ok(pg.locator(".mdx-box").count() == 0 and pg.locator("#j-text").bounding_box()["height"] > 300, "without the editor's file the plain box is there")
    pg.click("#j-text"); pg.keyboard.type("كلام عادي"); ok(until(pg, "/كلام عادي/.test((journal[jDay]||{}).text||'')", 5000), "and saves")
done()
