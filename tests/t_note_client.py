# 26 Dec: a note can be tied to one client (#26): chosen in the note, listed on the client's card, and it follows a rename.
from harness import *

SEL = "#kmodal select[data-kclient]"
CARD = "article.proj:has([data-cladd='Acme'])"

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(390, 844, **kw) as pg:
        pg.tab("notes")
        nid = pg.evaluate("notes.find(n=>!n.resolved&&!n.items).id")
        pg.evaluate("i=>kOpen(i)", nid)
        ok(pg.locator(SEL).count() == 1 and pg.locator(SEL).input_value() == "", "a note offers «no client» first")
        pg.locator(SEL).select_option("Acme")
        ok(until(pg, f"notes.find(n=>n.id==='{nid}').client==='Acme'"), "choosing a client saves it on the note")
        pg.click("#kmodal [data-kmclose]")
        ok("Acme" in pg.locator(f".kcard[data-nid='{nid}'] .k-labs").inner_text(), "the card says whose note it is")

        pg.tab("clients")
        ok(pg.locator(CARD + f" [data-clnote='{nid}']").count() == 1, "and it is listed on the client's card")
        pg.locator(CARD + f" [data-clnote='{nid}']").click()
        ok(not pg.locator("#kmodal").is_hidden() and pg.locator(SEL).input_value() == "Acme", "a press opens it there")
        pg.click("#kmodal [data-kmclose]")

        pg.locator(CARD + " [data-clnew]").click()
        ok(pg.locator("#kc select[data-kclient]").input_value() == "Acme", "a new note from the card starts tied to the client")
        pg.keyboard.type("متابعة المكالمة"); pg.click("#kc [data-kcclose]")
        ok(until(pg, "notes.some(n=>n.client==='Acme'&&n.text==='متابعة المكالمة')"), "it is saved with the client")
        ok(until(pg, "view==='clients'") and "متابعة المكالمة" in pg.locator(CARD).inner_text(), "and the client's page is back, with the new note on it")

        pg.locator(CARD + " [data-cledit]").click(); pg.fill("#cl-name", "Acme Two"); pg.click(".cl-form [type=submit]")
        ok(until(pg, f"notes.find(n=>n.id==='{nid}').client==='Acme Two'"), "renaming the client takes its notes along")

        pg.tab("notes"); pg.evaluate("i=>kOpen(i)", nid); pg.locator(SEL).select_option("")
        ok(until(pg, f"notes.find(n=>n.id==='{nid}').client===''"), "and the tie can be taken off")
        ok(not pg.errs, f"no script errors {pg.errs[:2]}")
with page(1280, 800) as pg:   # a wide screen: the note must not squeeze the client's page into a strip beside it
    pg.tab("notes"); nid = pg.evaluate("notes.find(n=>!n.resolved&&!n.items).id"); pg.evaluate("i=>kOpen(i)", nid); pg.locator(SEL).select_option("Acme"); pg.click("#kmodal [data-kmclose]")
    pg.tab("clients"); w = pg.evaluate("document.querySelector('#view').offsetWidth"); pg.locator(CARD + f" [data-clnote='{nid}']").click()
    ok(pg.evaluate("document.querySelector('#view').offsetWidth") == w, "opening a note leaves the client's page as wide as it was")
    ok(pg.locator("#kmodal .kmod").is_visible() and pg.locator("#kmodal .kmod").bounding_box()["width"] > 300, "and the note is readable over it")
    pg.click("#kmodal [data-kmclose]")
done()
