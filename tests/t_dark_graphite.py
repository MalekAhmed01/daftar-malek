# 24 Dec 2026: two darks to choose from in Settings, «أسود» (default) and «جرافيت», kept on the device like the look.
import json
from harness import *
src = open(f"{S}/t_colors.py", encoding="utf8").read()
exec(src[src.index("def lum"):src.index("VIEWS =")])   # lum, cr, TOK, LOW: the same contrast rules as t_colors
exec(src[src.index("VIEWS ="):src.index("SIZES =")])
NAMES = "paper side rail ct-s-0 sheet grid line hair ink muted accent-soft ct-on-accent".split()
BLACK = dict(zip(NAMES, "0E0E0E 070707 070707 ABABA8 181818 242424 333333 2A2A2A EDEDEB ABABA8 303030 0E0E0E".split()))
GRAPHITE = dict(zip(NAMES, "1C1C1E 161618 161618 ADADB3 262629 303033 3C3C40 333337 ECECEE ADADB3 39393E 1C1C1E".split()))
pressed = lambda k: f'[data-dark-set="{k}"][aria-pressed="true"]'

for scheme, by_hand in (("dark", None), ("light", "dark")):
    with page(1280, 860, scheme=scheme) as pg:
        how = "by hand" if by_hand else "from the device"
        if by_hand: pg.evaluate("LS.setItem('daftar-theme','dark')"); pg.reload(); pg.wait_for_timeout(900)
        toks = lambda: {n: pg.evaluate(TOK, n) for n in NAMES}
        metas = lambda: set(pg.evaluate("[...document.querySelectorAll('meta[name=\"theme-color\"]')].map(m=>m.content.replace('#','').toUpperCase())"))
        ok(toks() == BLACK, f"{how}: black is the default {toks()}")
        pg.tab("settings"); ok(pg.locator("[data-dark-set]").count() == 2, f"{how}: two darks to choose from")
        ok(pg.locator(pressed("black")).count() == 1, f"{how}: «أسود» is marked")
        pg.focus('[data-dark-set="graphite"]'); pg.keyboard.press("Enter"); pg.wait_for_timeout(150)
        ok(pg.evaluate("document.activeElement.dataset.darkSet") == "graphite", f"{how}: the keyboard stays on the button")
        ok(pg.locator(pressed("graphite")).count() == 1, f"{how}: «جرافيت» is marked")
        pg.reload(); pg.wait_for_timeout(900)
        ok(toks() == GRAPHITE, f"{how}: graphite stays after a reload {toks()}")
        ok(metas() == {GRAPHITE["paper"]}, f"{how}: the browser bar follows {metas()}")
        for look, accent in (("sage", "B4CBBB"), ("sand", "E3C79F")):
            pg.evaluate(f"LS.setItem('daftar-look','{look}')"); pg.reload(); pg.wait_for_timeout(900)
            ok(toks() == GRAPHITE and pg.evaluate(TOK, "accent") == accent, f"{how}: graphite with {look}")
            t = toks(); r = cr(t["accent-soft"], t["sheet"]); ok(r >= 1.3, f"{how} {look}: the chosen item stands out from a card ({r:.2f})")
            bad = {}
            for v in VIEWS:
                pg.tab(v); pg.mouse.move(1, 1); l = pg.evaluate(LOW)
                if l: bad[v] = l
            ok(not bad, f"{how} {look}: readable text on every page {json.dumps(bad, ensure_ascii=False)}")

# back to black without a reload; coloured notes on graphite, the quietest of them («chalk») still a card
with page(1280, 860, scheme="dark") as pg:
    pg.tab("settings"); pg.click('[data-dark-set="graphite"]'); pg.wait_for_timeout(150)
    pg.click('[data-dark-set="black"]'); pg.wait_for_timeout(150)
    ok(pg.evaluate(TOK, "paper") == "0E0E0E" and pg.locator(pressed("black")).count() == 1, "black comes back at once")
    for dark in ("black", "graphite"):
        pg.tab("settings"); pg.click(f'[data-dark-set="{dark}"]'); pg.tab("notes")
        r = cr(pg.evaluate(TOK, "kc-chalk"), pg.evaluate(TOK, "paper")); ok(r >= 1.2, f"{dark}: a «chalk» note stands out from the paper ({r:.2f})")
        bad = {}
        for c in "coral peach sand mint sage fog storm dusk blossom clay chalk".split():
            pg.evaluate(f"document.querySelectorAll('.kcard').forEach(e=>e.dataset.c='{c}')"); l = pg.evaluate(LOW)
            if l: bad[c] = l
        ok(pg.locator(".kcard").count() > 0 and not bad, f"{dark}: coloured notes can be read {bad}")

# light is not touched by the choice
with page(1280, 860, scheme="light") as pg:
    pg.evaluate("LS.setItem('daftar-dark','graphite')"); pg.reload(); pg.wait_for_timeout(900)
    ok(pg.evaluate(TOK, "paper") == "F8F7F2", "light stays light with graphite chosen")
    pg.evaluate("LS.setItem('daftar-theme','light')"); pg.emulate_media(color_scheme="dark"); pg.reload(); pg.wait_for_timeout(900)
    ok(pg.evaluate(TOK, "paper") == "F8F7F2", "light picked by hand on a dark device stays light")
    pg.evaluate("LS.setItem('daftar-theme','dark');LS.setItem('daftar-dark','<b>x')"); pg.reload(); pg.wait_for_timeout(900)
    ok(pg.evaluate(TOK, "paper") == "0E0E0E", "an unknown saved dark falls back to black")
    pg.tab("settings"); ok(pg.locator(pressed("black")).count() == 1, "and «أسود» is the one marked")
done()
