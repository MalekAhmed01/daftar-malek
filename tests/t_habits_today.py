from harness import *
# #146: the habits grid opens on today, and habits and money use the digits of the rest of the notebook
IN="""()=>{const w=document.querySelector('.hb-wrap').getBoundingClientRect(),c=document.querySelector('.hb-c[data-today]').getBoundingClientRect(),n=document.querySelector('td, tbody th.hb-n').getBoundingClientRect();
  return c.left>=w.left-1&&c.right<=n.left+1}"""
LEFT="document.querySelector('.hb-wrap').scrollLeft"
with page(390,844) as pg:
    pg.clock.set_system_time(testclock.noon().replace(day=20)); pg.evaluate("()=>{hbOn=mnyOn=true;routineItems=[{id:'a',t:'الفجر'},{id:'b',t:'الورد'}];goView('habits')}"); pg.wait_for_timeout(300)
    ok(pg.evaluate("+today().slice(8)")==20,"(the 20th, whatever today is: late enough in the month to need the scroll)")
    ok(pg.evaluate(IN),"today's column is on the screen when the page opens")
    at=pg.evaluate(LEFT); pg.click(".hb-c[data-today]"); pg.wait_for_timeout(400); ok(abs(pg.evaluate(LEFT)-at)<2,"marking a day does not move the grid")
    pg.evaluate("document.querySelector('.hb-wrap').scrollLeft=0"); pg.evaluate("render()"); ok(abs(pg.evaluate(LEFT))<2,"nor does a redraw, wherever I scrolled")
    pg.evaluate("scrollTo(0,0)"); pg.click('[data-hbm="-1"]'); pg.wait_for_timeout(200); ok(abs(pg.evaluate(LEFT))<2,"another month opens on its first day")
    pg.click('[data-hbm="1"]'); pg.wait_for_timeout(200); ok(pg.evaluate(IN),"and coming back opens on today")
    pg.tab("today"); pg.tab("habits"); ok(pg.evaluate(IN),"and so does opening the page again")
    pg.click('[data-hbm="-1"]'); pg.tab("today"); pg.tab("habits"); ok(pg.evaluate("hbMonth===today().slice(0,7)") and pg.evaluate(IN),"even after I left it on another month")
    EAST="/[٠-٩۰-۹]/.test(document.querySelector('#view').innerText+[...document.querySelectorAll('#view [aria-label]')].map(e=>e.ariaLabel).join())"
    ok(not pg.evaluate(EAST),"habits: digits are 0-9")
    pg.evaluate("()=>{ldTab='sheets';const m=today().slice(0,7);mnyM[m]={m,upd:1,avail:1234.5,exp:[{id:'e',name:'إيجار',amount:1000,done:true}],jobs:[{id:'j',name:'فيديو',price:2500,paid:0}]};goView('money')}"); pg.wait_for_timeout(300)
    ok(not pg.evaluate(EAST) and "2,500" in pg.inner_text("#view"),"money: digits are 0-9")
done()
