# 26 Dec: a list is for watching or for listening. What is listened to plays in the floating card where the press was,
# is never "finished" and does not fill «أكمل من حيث توقفت».
from watchmock import *
P = "#wv-player"
Q = "قرآن"
def shelf(pg, name): return next((r for r in rows(pg).values() if r.get("kind") == "shelf" and r.get("title") == name), {})
def lid(pg, name): return pg.evaluate("n=>wvLists.find(l=>l.title===n)?.id", name)
def told(pg): return stored(pg, lambda: ["playVideo", []] in player(pg).evaluate("got"))
for build in (None, SB_BUILD):
    print("==", "account" if build else "GitHub")
    with page(1280, 800, **({"build": build} if build else {})) as pg:
        outside(pg); pg.evaluate("goView('watch')")
        pg.click("#view [data-wv-newlist]"); pg.fill("#wv-name", Q); pg.click("#wv-ov [data-wv-kind=listen]"); pg.click("#wv-ov [type=submit]")
        ok(stored(pg, lambda: shelf(pg, Q).get("listen") is True), "a new list can be for listening")
        add(pg, f"https://youtu.be/{V[0]} https://youtu.be/{V[1]}", Q); add(pg, f"https://youtu.be/{V[2]}", "Study")
        ok(stored(pg, lambda: shelf(pg, "Study")) and not shelf(pg, "Study").get("listen"), "a list is for watching unless said")
        a, b, c, L = "w" + V[0], "w" + V[1], "w" + V[2], lid(pg, Q)
        until(pg, "watchList.length===3")
        # as if all three had been opened before
        pg.evaluate("ids=>Promise.all(ids.map((i,n)=>wvCol().doc(i).update({openedAt:Date.now()-n*1000})))", [a, b, c])
        pg.evaluate("goView('watch:list/x');goView('watch')"); until(pg, "document.querySelector('#view [data-wv-shelf=now]')")
        now = pg.evaluate("[...document.querySelectorAll('#view [data-wv-shelf=now] [data-wv-open]')].map(e=>e.dataset.wvOpen)")
        ok(now == [c], f"what is listened to is not under «continue»: {now}")
        part = f"#view [data-wv-shelf='{L}']"
        ok(pg.locator(part + " .wv-hplay").count() == 1 and pg.evaluate("document.querySelector('#view .wv-results [data-wv-shelf]').dataset.wvShelf") == L, "one card at the top, with one-press play")
        pg.click(part + f" [data-wv-open='{a}']")
        ok(until(pg, "document.querySelector('#wv-player.wv-float:not([hidden]) iframe')") and told(pg), "one press plays it in the floating card")
        ok(pg.evaluate("location.hash") == "#/watch" and frames(pg) == 1, "without leaving the page")
        pg.evaluate(f"goView('watch:list/{L}')"); pg.click(f"#view .wv-card [data-wv-open='{b}']"); ok(until(pg, f"wvPid==='{b}'") and frames(pg) == 1 and told(pg), "another takes its place")
        pg.evaluate("goView('today')"); pg.wait_for_timeout(300); ok(pg.is_visible(P + " iframe"), "it goes on while moving around")
        pg.evaluate(f"goView('watch:list/{L}')"); until(pg, "document.querySelector('#view .wv-card')")
        ok(pg.locator("#view [data-wv-tab]").count() == 0, "no «finished» in a listening list")
        pg.click(f"#view .wv-card [data-wv-open='{a}']"); ok(until(pg, f"wvPid==='{a}'") and pg.evaluate("location.hash") == f"#/watch/list/{L}", "a card plays in place too")
        pg.locator(card(pg, a) + " [data-wv-menu]").click()
        ok(pg.locator(".pop [data-wv-done]").count() == 0 and pg.locator(".pop [data-wv-page]").count() == 1, "its menu: no «done», and a way to its page")
        pg.click(".pop [data-wv-page]"); ok(over_slot(pg) and until(pg, "document.querySelector('#w-text')") and pg.locator("#view [data-wv-done]").count() == 0, "the page with the notes, without «done»")
        # kind changed from the list's menu: what had been finished is finished again
        pg.evaluate(f"wvCol().doc('{a}').update({{done:true}})"); pg.evaluate(f"goView('watch:list/{L}')"); ok(until(pg, "document.querySelectorAll('#view .wv-card').length===2"), "a finished one is still there to listen to")
        pg.click("#view [data-wv-lmenu]"); pg.click(".pop [data-wv-lkind]")
        ok(stored(pg, lambda: not shelf(pg, Q).get("listen")) and until(pg, "document.querySelector('#view [data-wv-tab=done]')&&document.querySelectorAll('#view .wv-card').length===1"), "made a watching list, from its menu")
        pg.click("#toast button"); ok(stored(pg, lambda: shelf(pg, Q).get("listen") is True), "with undo")
        pg.evaluate("wvStop()")
        # Spotify: the card stays for the press inside it
        add(pg, f"https://open.spotify.com/track/{SP}", Q); pg.evaluate("goView('watch')"); until(pg, f"document.querySelector(\"{part} [data-wv-go]\")")
        pg.click(part + " [data-wv-go]"); pg.click(f"#view .wv-card [data-wv-open='s_track_{SP}']"); ok(until(pg, "document.querySelector('#wv-player.wv-float:not([hidden]) iframe')") and pg.evaluate("location.hash") == f"#/watch/list/{L}", "Spotify too")
print("== phone")
with page(390, 800) as pg:
    outside(pg); pg.evaluate("goView('watch')"); pg.click("#view [data-wv-newlist]"); pg.fill("#wv-name", Q); pg.click("#wv-ov [data-wv-kind=listen]"); pg.click("#wv-ov [type=submit]")
    until(pg, "wvLists.length===1&&wvList"); add(pg, f"https://youtu.be/{V[0]}"); until(pg, "watchList.length===1"); pg.evaluate("goView('watch')")
    pg.click("#view .wv-hplay"); ok(until(pg, "document.querySelector('#wv-player.wv-float:not([hidden]) iframe')"), "plays in the card")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "nothing sticks out")
done()
