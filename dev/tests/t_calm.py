from harness import *
# real motion on: the page fades in when you change page, and nothing replays when you change something on it
ANIM="document.getAnimations().filter(a=>a.animationName==='viewin'&&a.playState==='running').length"
with page(1300,900,motion="no-preference") as pg:
    pg.tab("all"); pg.evaluate("goView('today')"); n=pg.evaluate(ANIM); ok(n>0,f"changing page: the page fades in ({n})")
    pg.wait_for_timeout(800)
    pg.evaluate("write('d1018-3',{pri:'blue'})"); pg.wait_for_timeout(30); n=pg.evaluate(ANIM); ok(n==0,f"editing a task: nothing replays ({n})")
    pg.evaluate("render()"); pg.wait_for_timeout(30); ok(pg.evaluate(ANIM)==0,"a redraw: nothing replays")
    pg.tab("notes"); pg.wait_for_timeout(800)
    nid=pg.evaluate("notes.find(n=>!n.resolved).id"); pg.evaluate(f"writeNote('{nid}',{{color:'sand'}})"); pg.wait_for_timeout(30)
    ok(pg.evaluate(ANIM)==0,"note colour change: nothing replays")
    pg.evaluate(f"writeNote('{nid}',{{pinned:true}})"); pg.wait_for_timeout(30); ok(pg.evaluate(ANIM)==0,"pin: nothing replays")
done()
