# 26 Dec: the writing box in the notes: a new note, an open note, links and limits. The journal is in t_md_editor.py.
from harness import *
from md_kit import *

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(1280, 900, **kw) as pg:   # notes
        pg.tab("notes"); pg.click("[data-kcopen=text]"); ok(ready(pg, "n-text") and here(pg, "n-text"), "a new note opens in the new box, ready to type")
        look(pg, "n-text"); typing(pg, "n-text")
        pg.click(ED("n-text")); pg.keyboard.press(SELECT_ALL); pg.keyboard.type("## خطة"); pg.keyboard.press("Enter"); pg.keyboard.type("كلام"); pg.keyboard.press("ControlOrMeta+Enter")
        ok(until(pg, "notes.some(n=>n.text==='## خطة\\nكلام')", 5000), "Ctrl+Enter saves the note as Markdown")
        pg.evaluate("document.activeElement.blur()"); nid = pg.evaluate("notes.find(n=>n.text==='## خطة\\nكلام').id"); pg.click("[data-kcopen=text]"); ready(pg, "n-text")
        pg.keyboard.press("ControlOrMeta+z"); ok(value(pg, "n-text") == "", "undo in a new note does not bring the last one back"); pg.keyboard.press("Escape")
        pg.evaluate("i=>kOpen(i)", nid); ok(ready(pg, "km-text"), "a note opens in the same box, with no «edit» step")
        ok(pg.locator(ED("km-text") + " .md-h2").count() == 1 and pg.locator("#kmodal [data-kmedit]").count() == 0, "formatted, and nothing to press first")
        look(pg, "km-text"); typing(pg, "km-text")
        pg.click('#kmodal [data-kmenu^="color|"]'); ok(value(pg, "km-text") == "كلم هنا", "opening the colours keeps the words"); pg.keyboard.press("Escape")
        pg.click(ED("km-text")); pg.keyboard.press("Escape"); ok(until(pg, f"document.querySelector('#kmodal').hidden&&notes.find(n=>n.id==='{nid}').text==='كلم هنا'", 5000), "Escape saves and closes")


with page(1280, 900) as pg:   # safety
    pg.tab("notes"); pg.click("[data-kcopen=text]"); ready(pg, "n-text")
    pg.keyboard.type("[دوس](javascript:window.pwned=1) <img src=x onerror=window.pwned=1> [ok](https://example.com/a)")
    pg.keyboard.press("Enter"); ok(pg.locator(ED("n-text") + " img:not(.cm-widgetBuffer)").count() == 0 and not pg.evaluate("window.pwned"), "markup in the text stays text")
    ok(pg.evaluate("[...document.querySelectorAll('.mdx-box .md-a')].map(a=>a.dataset.href)") == ["https://example.com/a"], "only a web address becomes a link")
    pg.evaluate("window.open=u=>{window.went=u}"); pg.click(ED("n-text") + " .md-a"); ok(pg.evaluate("window.went") == "https://example.com/a", "a press opens it")
    pg.evaluate("()=>{const b=document.getElementById('n-text');b.value='ا'.repeat(19999);b.setSelectionRange(19999,19999);b.focus()}")
    pg.keyboard.type("بب"); ok(len(value(pg, "n-text")) == 20000, "a note keeps its limit of 20,000 letters")
    pg.evaluate("()=>{document.getElementById('n-text').readOnly=true;document.getElementById('n-text').value='كلمة'}"); pg.keyboard.type("ب"); ok(value(pg, "n-text") == "كلمة" and pg.locator(ED("n-text")).get_attribute("contenteditable") == "false", "a box that is read only takes nothing")
done()
