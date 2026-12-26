# #13: days on the nights the clock changes (Egypt: 30 April 2027 has no 00:xx, 28 October 2027 has 25 hours), midnight with the page open,
# and a double press on a repeating task.
from harness import *
DAYS="()=>({d:today(),m1:plusDays(-1),p1:plusDays(1),p2:plusDays(2),ago:daysAgo(1),ago6:daysAgo(6),l:dayLabel(plusDays(1)),up:upDays().map(x=>x.d||x[0]||x)})"
def at(pg,iso): pg.clock.set_system_time(iso)
with page(1100,900) as pg:
    pg.wait_for_timeout(300)
    for iso,want in (("2027-04-29T23:30:00+02:00",("2027-04-29","2027-04-28","2027-04-30","2027-05-01","2027-04-23")),
                     ("2027-05-01T00:30:00+03:00",("2027-05-01","2027-04-30","2027-05-02","2027-05-03","2027-04-25")),
                     ("2027-10-28T00:30:00+03:00",("2027-10-28","2027-10-27","2027-10-29","2027-10-30","2027-10-22")),
                     ("2027-10-29T23:30:00+02:00",("2027-10-29","2027-10-28","2027-10-30","2027-10-31","2027-10-23"))):
        at(pg,iso); g=pg.evaluate(DAYS); ok((g["d"],g["m1"],g["p1"],g["p2"],g["ago6"])==want and g["ago"]==g["m1"] and g["l"]=="بكره",f"{iso}: {g['d']} {g['m1']} {g['p1']} {g['p2']} {g['ago6']}")
        for v in ("week","upcoming","today"):
            pg.evaluate(f"goView('{v}')")
        bars=pg.evaluate("(()=>{goView('focus');return [...document.querySelectorAll('.tb-days span')].map(s=>+s.textContent)})()"); days=pg.evaluate("[...Array(14)].map((_,i)=>+plusDays(i-13).slice(8))"); ok(bars==days and len(set(bars))==14,f"{iso}: the 14-day chart has 14 different days {bars}")
T=testclock.today().isoformat()
with page(1100,900) as pg:
    at(pg,T+"T23:59:30"+testclock.noon().isoformat()[-6:]); tom=pg.evaluate("plusDays(1)")
    pg.evaluate("d=>write('tmid',{title:'مهمة بعد نص الليل',area:'work',kind:'',pri:'blue',status:'open',planDate:d,createdAt:1},true)",tom); pg.evaluate("goView('today')"); pg.wait_for_timeout(300)
    ok("مهمة بعد نص الليل" not in pg.inner_text("#view"),"tomorrow's task is not in today yet")
    pg.clock.run_for(90000); ok(until(pg,"document.querySelector('#view').innerText.includes('مهمة بعد نص الليل')"),"at midnight the open page moves to the new day by itself")
    ok(pg.evaluate("(()=>{qaDefaults();return qaDaySel})()")==tom,"and a new task goes to the new day, not to yesterday")
with page(1100,900) as pg:
    at(pg,T+"T23:59:30"+testclock.noon().isoformat()[-6:]); pg.evaluate("goView('week')"); pg.wait_for_timeout(200)
    pg.evaluate("void(db.current=()=>new Promise(()=>{}))")   # the daily sheet stays shut: it opens by itself at night and redraws the page, which is not what is tested here
    pg.evaluate("()=>{const d=document.createElement('div');d.contentEditable='true';d.id='typing';document.querySelector('#view').append(d);d.focus()}"); pg.clock.run_for(90000); pg.wait_for_timeout(200)
    ok(pg.locator("#typing").count()==1,"while something is being written the page waits"); pg.evaluate("document.querySelector('#typing').blur()"); pg.clock.run_for(120000); ok(until(pg,"!document.querySelector('#typing')"),"and moves when it is left alone")
with page(1100,900) as pg:
    pg.evaluate("write('trep',{title:'الجيم',area:'personal',kind:'',pri:'blue',status:'open',planDate:today(),createdAt:1,repeat:{days:[0,1,2,3,4,5,6]}},true)"); pg.wait_for_timeout(300)
    pg.evaluate("()=>{const t=tasks.find(x=>x.id==='trep');return Promise.all([toggleTask(t),toggleTask(t)])}"); pg.wait_for_timeout(1200)
    cp=[x for x in pg.gh.load_json("tasks").values() if x.get("repeatOf")=="trep"]; ok(len(cp)==1,f"two quick presses finish it once: {len(cp)}")
    cid=pg.evaluate("tasks.find(x=>x.repeatOf==='trep').id"); pg.evaluate("id=>toggleTask(tasks.find(x=>x.id===id))",cid); pg.wait_for_timeout(300); pg.evaluate("toggleTask(tasks.find(x=>x.id==='trep'))"); pg.wait_for_timeout(1200)
    ok(len([x for x in pg.gh.load_json("tasks").values() if x.get("repeatOf")=="trep"])==1,"and it can be undone and finished again")
with page(1100,900,motion="no-preference") as pg:   # with the tick's animation, which waits before it saves
    pg.wait_for_timeout(300)
    pg.evaluate("write('trep2',{title:'المشي',area:'personal',kind:'',pri:'blue',status:'open',planDate:today(),createdAt:2,repeat:{days:[0,1,2,3,4,5,6]}},true)"); pg.evaluate("goView('today')"); pg.wait_for_timeout(300)
    pg.evaluate("()=>{const b=document.querySelector('[data-toggle=\"trep2\"]');b.click();setTimeout(()=>b.click(),100);setTimeout(()=>{const c=document.querySelector('[data-toggle=\"trep2\"]');if(c)c.click()},250)}"); pg.wait_for_timeout(2000)
    cp=[x for x in pg.gh.load_json("tasks").values() if x.get("repeatOf")=="trep2"]; ok(len(cp)==1,f"quick presses on its box finish it once: {len(cp)}")
done()
