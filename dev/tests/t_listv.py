# 15 Dec (#96): on desktop the side menu disappeared on Habits and Money, because LISTV (v3parts/zzzzzz_design.py) did not
# list them. Every page except Settings keeps the menu.
from harness import *
with page(1280,900) as pg:
    for v in ["today","upcoming","all","clients","team","proj","focus","week","notes","content","journal","files","habits","money"]:
        pg.evaluate(f"goView('{v}')"); pg.wait_for_timeout(150)
        ok(pg.evaluate("document.body.classList.contains('lists-on')"), f"desktop side menu stays on «{v}»")
done()
