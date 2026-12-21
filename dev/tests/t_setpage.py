# 22 Dec 2026: the settings page is split into named cards (one row per setting, the control on the far side), with an index.
from harness import *
KEYS=["app","menu","areas","routine","sheet","goals","timer","links","news","trash"]
for name,w,h in [("phone",400,860),("desk",1280,900)]:
    with page(w,h) as pg:
        pg.tab("settings"); pg.wait_for_timeout(300)
        got=pg.evaluate("[...document.querySelectorAll('#view [data-setsec]')].map(s=>s.dataset.setsec)")
        ok(got==KEYS,name+": the groups, in order: %s"%got)
        ok(pg.evaluate("[...document.querySelectorAll('.set-nav [data-setgo]')].map(b=>b.dataset.setgo)")==KEYS,name+": the index has one entry per group")
        ok(pg.evaluate("[...document.querySelectorAll('#view [data-setsec]')].every(s=>s.querySelector('.set-card'))"),name+": every group sits in a card")
        # on/off settings live in the menu group, not in «الدفتر»
        ok(pg.evaluate("['mn-content','mny-on','hb-on','cdn-on'].every(i=>document.getElementById(i).closest('[data-setsec]').dataset.setsec==='menu')"),name+": every «show in the menu» switch is in the menu group")
        # the controls of a card line up: all switches end at the same edge
        xs=pg.evaluate("[...document.querySelectorAll('[data-setsec=menu] input[role=switch]')].map(e=>Math.round(e.getBoundingClientRect().left))")
        ok(len(xs)>=11 and len(set(xs))==1,name+": switches line up on one edge %s"%sorted(set(xs)))
        ok(pg.evaluate("[...document.querySelectorAll('[data-setsec=menu] .set-row')].every(e=>e.offsetHeight>=44)"),name+": switch rows are at least 44px tall")
        # nothing is cut or runs out of its card
        out=pg.evaluate("""[...document.querySelectorAll('#view .set-card')].flatMap(c=>{const r=c.getBoundingClientRect();
          return [...c.querySelectorAll('input,button,select,label,span')].filter(e=>e.offsetParent&&(e.getBoundingClientRect().left<r.left-1||e.getBoundingClientRect().right>r.right+1)).map(e=>e.outerHTML.slice(0,90))})""")
        ok(out==[],name+": everything stays inside its card %s"%out[:3])
        ok(not pg.evaluate("document.documentElement.scrollWidth>innerWidth"),name+": no sideways scroll")
        # index: goes there, moves the focus, marks where you are
        pg.click('.set-nav [data-setgo="timer"]')
        ok(until(pg,"(r=>r.top>=0&&r.top<innerHeight/2)(document.querySelector('[data-setsec=timer]').getBoundingClientRect())"),name+": the index jumps to the group")
        ok(pg.evaluate("document.activeElement.dataset.setsec")=="timer",name+": focus moves to the group")
        ok(until(pg,"document.querySelector('.set-nav [aria-current]')?.dataset.setgo==='timer'"),name+": the index marks the group you are in")
        # keyboard: a switch keeps the focus after it saves and the page is drawn again
        pg.focus('#mn-journal'); pg.keyboard.press("Space"); pg.wait_for_timeout(300)
        ok(pg.evaluate("mnHidden('journal')&&document.activeElement.id==='mn-journal'"),name+": Space flips a switch and the focus stays on it")
        pg.evaluate("goView('focus')"); pg.wait_for_timeout(150); pg.evaluate("document.querySelector('[data-goto-set]').click()")
        ok(until(pg,"(r=>r&&r.top>=-1&&r.top<innerHeight/2)(document.querySelector('[data-setsec=timer]')?.getBoundingClientRect())"),name+": «إعدادات التايمر» lands on the timer group")
done()
