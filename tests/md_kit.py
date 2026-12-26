# Shared by t_md_editor (the journal) and t_md_notes: the writing box (47_md_editor.js), its look and its typing.
from harness import SELECT_ALL, ok, until

ED = lambda i: f'.mdx-box[data-md="{i}"] .cm-content'
LINES = "i=>[...document.querySelectorAll(`.mdx-box[data-md='${i}'] .cm-line`)].map(l=>l.innerText.replace(/[\\u200b\\ufeff\\n]/g,'').trim())"
seen = lambda pg, i: pg.evaluate(LINES, i)
value = lambda pg, i: pg.input_value("#" + i)
def ready(pg, i):
    pg.set_default_timeout(6000)
    return until(pg, f"document.querySelector('.mdx-box[data-md=\"{i}\"] .cm-content')", 8000)


here = lambda pg, i: pg.evaluate("i=>!!document.activeElement.closest(`.mdx-box[data-md='${i}']`)", i)
MD = "## المطلوب\nكلام **مهم** و==مظلل== و~~ملغي~~\n- أول\n- [ ] مهمة\n- [x] خلصت\n> اقتباس\nوسط"


def look(pg, i):
    """the look, and that nothing of it reaches the text"""
    pg.click(ED(i)); pg.keyboard.press(SELECT_ALL); pg.keyboard.press("Backspace")
    pg.evaluate("([i,t])=>{const b=document.getElementById(i);b.value=t;b.setSelectionRange(t.length,t.length)}", [i, MD])
    s = seen(pg, i)
    ok(s[0] == "المطلوب" and "**" not in s[1] and "==" not in s[1] and "~~" not in s[1], f"{i}: the signs are hidden: {s}")
    ok(pg.locator(ED(i) + " .md-h2").count() == 1 and pg.inner_text(ED(i) + " .md-b") == "مهم", f"{i}: a heading and bold words look so")
    ok(pg.locator(ED(i) + " .md-tick").count() == 2 and pg.locator(ED(i) + " .md-q").count() == 1, f"{i}: boxes and a quote are drawn")
    ok(value(pg, i) == MD, f"{i}: the text is still the Markdown that was typed")
    dirs = pg.evaluate("i=>[...document.querySelectorAll(`.mdx-box[data-md='${i}'] .cm-line`)].map(l=>getComputedStyle(l).direction)", i)
    ok(set(dirs) == {"rtl"}, f"{i}: a ticked line stays right to left (its x is not a word): {dirs}")
    at = MD.index("مهم") + 1
    pg.evaluate("([i,n])=>{const b=document.getElementById(i);b.focus();b.setSelectionRange(n,n)}", [i, at])
    ok("**مهم**" in seen(pg, i)[1] and "==" not in seen(pg, i)[1], f"{i}: the signs show where the cursor is, only there: {seen(pg, i)[1]}")
    pg.locator(ED(i) + " .md-tick").first.click()
    ok("- [x] مهمة" in value(pg, i), f"{i}: a press on the box ticks it in the text")


def typing(pg, i):
    pg.click(ED(i)); pg.keyboard.press(SELECT_ALL); pg.keyboard.press("Backspace"); K = pg.keyboard
    K.type("- أول"); K.press("Enter"); K.type("تاني"); K.press("Enter"); K.press("Enter"); K.type("كلام")
    ok(value(pg, i).split("\n")[:2] == ["- أول", "- تاني"] and value(pg, i).split("\n")[-1] == "كلام", f"{i}: Enter goes on with the list, twice leaves it: {value(pg, i)!r}")
    K.press("Enter"); K.type("- [ ] مهمة"); K.press("Enter"); K.type("بعدها")
    ok(value(pg, i).endswith("- [ ] مهمة\n- [ ] بعدها"), f"{i}: the same with boxes: {value(pg, i)!r}")
    n = len(value(pg, i)); K.press("ControlOrMeta+z"); ok(len(value(pg, i)) < n, f"{i}: undo")
    # a capital Z, as a keyboard sends with Shift: off a Mac a small one is read as undo
    K.press("ControlOrMeta+Shift+Z"); ok(len(value(pg, i)) == n, f"{i}: redo")
    pg.evaluate("([i,t])=>{const b=document.getElementById(i);b.value=t;b.setSelectionRange(0,3)}", [i, "كلم هنا"])
    pg.locator(f'.mdx-box[data-md="{i}"] [data-mdb=bold]').click(); ok(value(pg, i) == "**كلم** هنا", f"{i}: the Bold button: {value(pg, i)!r}")
    pg.locator(f'.mdx-box[data-md="{i}"] [data-mdb=bold]').click(); ok(value(pg, i) == "كلم هنا", f"{i}: and again takes it off: {value(pg, i)!r}")
    pg.locator(f'.mdx-box[data-md="{i}"] [data-mdb=task]').click(); ok(value(pg, i) == "- [ ] كلم هنا", f"{i}: the box button: {value(pg, i)!r}")
    pg.locator(f'.mdx-box[data-md="{i}"] [data-mdb=list]').click(); ok(value(pg, i) == "- كلم هنا", f"{i}: a box becomes a point: {value(pg, i)!r}")
    pg.locator(f'.mdx-box[data-md="{i}"] [data-mdb=head]').click(); ok(value(pg, i) == "## كلم هنا" and here(pg, i), f"{i}: a point becomes a heading, the cursor stays: {value(pg, i)!r}")
    pg.locator(f'.mdx-box[data-md="{i}"] [data-mdb=head]').click(); ok(value(pg, i) == "كلم هنا", f"{i}: and back to words: {value(pg, i)!r}")
