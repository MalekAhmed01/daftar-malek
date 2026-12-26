# 26 Dec: an item typed in the «new item» box and not entered is part of the list: it is kept when the note closes, is saved, or is drawn again.
from harness import *

HIDE = "()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.visibilityState}"
KC, KM = '[data-klnew="kc"]', '[data-klnew="km"]'
NOTE = "notesCol.doc('k1').set({title:'مشتريات',text:'',items:[{id:'i1',t:'لبن',done:false}],area:'',review:false,resolved:false,by:'malek',createdAt:1,order:-9e14})"


def items(pg, title="مشتريات"): return [[i["t"] for i in n["items"]] if n.get("items") else n["text"] for n in pg.gh.load_json("notes").values() if n.get("title") == title]
def saved(pg): pg.wait_for_timeout(100); return until(pg, "!db.busy()", 9000)
def start(pg): pg.tab("notes"); pg.evaluate(f"()=>{{{NOTE}}}"); until(pg, "notes.some(n=>n.id==='k1')"); saved(pg); pg.evaluate("kOpen('k1')"); pg.click(KM); pg.keyboard.type("عيش")


def composer(pg, title, how):
    pg.tab("notes"); pg.click("[data-kcopen=list]"); pg.fill("#kc-title", title); pg.click(KC); pg.keyboard.type("لبن"); pg.keyboard.press("Enter"); pg.keyboard.type("عيش")
    how(pg); saved(pg); pg.evaluate("document.activeElement.blur()"); return items(pg, title)


for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(1280, 900, **kw) as pg:   # a new note
        two = [["لبن", "عيش"]]
        for title, how in (("زر", lambda p: p.click("[data-kcclose]")), ("خارج", lambda p: p.mouse.click(1270, 890)), ("هروب", lambda p: p.keyboard.press("Escape"))):
            got = composer(pg, title, how); ok(got == two, f"a new list closed by {title}: the last item is there: {got}")
        pg.click("[data-kcopen=list]"); pg.fill("#kc-title", "وحيد"); pg.click(KC); pg.keyboard.type("فقط"); pg.click("[data-kcclose]"); saved(pg); ok(items(pg, "وحيد") == [["فقط"]], f"also when it is the only one: {items(pg, 'وحيد')}")
        pg.click("[data-kcopen=list]"); pg.fill("#kc-title", "لون"); pg.click(KC); pg.keyboard.type("باق"); pg.click('#kc [data-kmenu^="color|kc"]'); pg.click('[data-kcolor="kc|sand"]')
        ok(pg.input_value(KC) == "باق", f"choosing a colour keeps it in its box: {pg.input_value(KC)!r}"); pg.click("#kc [data-kclist]"); ok(pg.input_value("#n-text") == "باق", f"turned into a text, it is a line: {pg.input_value('#n-text')!r}")
        pg.click("[data-kcclose]"); saved(pg); ok(items(pg, "لون") == ["باق"], f"and is saved: {items(pg, 'لون')}")
        pg.click("[data-kcopen=list]"); ok(pg.input_value(KC) == "", "the next new list starts empty"); pg.keyboard.press("Escape")
    with page(1280, 900, **kw) as pg:   # an open note
        start(pg); pg.click('#kmodal [data-kmenu^="color|"]'); ok(pg.input_value(KM) == "عيش", f"open note: a menu keeps it in its box: {pg.input_value(KM)!r}"); pg.keyboard.press("Escape")
        pg.click("#kmodal [data-kmclose]"); saved(pg); ok(items(pg) == [["لبن", "عيش"]], f"open note, closed: the item is there: {items(pg)}")
        for i, how in enumerate((lambda: pg.keyboard.press("Escape"), lambda: pg.click(".kcard:not([data-nid='k1']) .k-text"))):
            pg.evaluate("kClose()"); start(pg); how(); saved(pg); ok(items(pg) == [["لبن", "عيش"]], f"closed by {['Escape', 'opening another note'][i]}: {items(pg)}")
        pg.evaluate("kClose()"); start(pg); pg.evaluate(HIDE); saved(pg); ok(items(pg) == [["لبن", "عيش"]], f"the app goes to the background: saved: {items(pg)}")
        ok(pg.input_value(KM) == "" and pg.evaluate("document.activeElement.dataset.klnew") == "km", "it moved into the list, and the box is ready for the next"); pg.keyboard.press("Escape"); saved(pg); ok(items(pg) == [["لبن", "عيش"]], f"not twice: {items(pg)}")
        start(pg); pg.fill("#km-title", "مشتريات"); pg.click(KM); pg.evaluate("kSave()"); saved(pg); ok(pg.input_value(KM) == "عيش" and items(pg) == [["لبن"]], "the save after a pause does not cut an item in the middle of its word")
        pg.click('#kmodal [data-kmenu^="more|"]'); pg.click('[data-ktoggle="k1"]'); saved(pg); ok(items(pg) == ["لبن\nعيش"], f"turned into a text, it is a line: {items(pg)}"); pg.evaluate("kClose()")
        start(pg); pg.click("#kmodal [data-nresolve]"); saved(pg); n = pg.gh.load_json("notes")["k1"]; ok(n["resolved"] and [i["t"] for i in n["items"]] == ["لبن", "عيش"], f"archived with it: {n['items']}")
        start(pg); pg.click('#kmodal [data-kmenu^="more|"]'); pg.click('[data-kcopy="k1"]'); saved(pg); ok(items(pg) == [["لبن", "عيش"]] * 2, f"a copy has it too: {items(pg)}")
        start(pg); pg.click("#kmodal [data-ntask]"); ok("عيش" in pg.input_value("#f-title"), f"and a task made from the note: {pg.input_value('#f-title')!r}"); pg.keyboard.press("Escape")
        pg.evaluate("kClose()"); start(pg); c = pg.locator(".kcard:not([data-nid='k1'])").first; c.hover(); c.locator("[data-ntask]").click(); saved(pg); ok(items(pg)[0] == ["لبن", "عيش"], f"another note is made a task: the open one keeps its item: {items(pg)}"); pg.keyboard.press("Escape")
        if build: pg.evaluate("kClose()"); start(pg); pg.evaluate("btPut()"); saved(pg); ok(items(pg)[0] == ["لبن", "عيش"], f"signed out: what is typed is sent first: {items(pg)}")
    with page(390, 844, **kw) as pg:   # a phone: «back» closes the note
        start(pg); pg.go_back(); ok(until(pg, "document.querySelector('#kmodal').hidden"), "phone: back closes the note"); saved(pg); ok(items(pg) == [["لبن", "عيش"]], f"with its last item: {items(pg)}")
done()
