# 25 Dec 2026: «saved» is never said alone while the words are only on this device. Both stores: an account said «تم الحفظ» with no network.
from harness import *
from deals_kit import day, fill, save
OFF = "v=>Object.defineProperty(navigator,'onLine',{get:()=>v,configurable:true})"

def quick(pg, title):
    """the + sheet: adds a task and gives back the line it shows"""
    pg.fill("#cap-title", title); pg.press("#cap-title", "Enter"); until(pg, "document.querySelector('#cap-done-t').textContent.includes('تم الحفظ')&&!document.querySelector('#cap-done').hidden"); return pg.inner_text("#cap-done-t")

for build in (SB_BUILD, "stage_full.html"):
    with page(400, 900, build=build) as pg:
        until(pg, "loaded"); pg.click("#tabs [data-quickadd]"); t = quick(pg, "متصل"); ok("على هذا الجهاز" not in t, f"{build}: online: only saved: {t}"); until(pg, "!db.busy()", 15000)
        # no network, and the browser knows
        pg.gh.offline = True; pg.evaluate(OFF, False); t = quick(pg, "بلا شبكة"); ok("على هذا الجهاز" in t, f"{build}: no network: it says it is only on this device: {t}")
        pg.keyboard.press("Escape"); pg.tab("clients"); pg.click('[data-dlnew="الواحة"]'); fill(pg, 3, day(0), day(10), 100); save(pg)
        ok("على هذا الجهاز" in pg.inner_text("#toast"), f"{build}: an agreement too: {pg.inner_text('#toast')}")
        # connected to a network that does not answer: known once a save has failed
        pg.evaluate(OFF, True); until(pg, "db.why&&!document.querySelector('#sync').hidden&&document.querySelector('#sync').classList.contains('err')", 15000); pg.tab("today"); pg.click("#tabs [data-quickadd]"); t = quick(pg, "شبكة لا ترد"); ok("على هذا الجهاز" in t, f"{build}: the server does not answer: {t}")
        # back: it is sent, and the message is plain again
        pg.gh.offline = False; pg.evaluate("dispatchEvent(new Event('online'))"); ok(until(pg, "!db.busy()", 20000), f"{build}: back online: all is sent"); t = quick(pg, "رجع الاتصال"); ok("على هذا الجهاز" not in t, f"{build}: and it is only saved again: {t}")

with page(400, 900, build=SB_BUILD) as pg:
    # the session ended (the sign-in window would cover the sheet, so it is asked directly)
    until(pg, "loaded"); pg.evaluate("db.authBad=true"); t = pg.evaluate("capHeld()"); ok("على هذا الجهاز" in t, "account: the session ended: " + t)
done()
