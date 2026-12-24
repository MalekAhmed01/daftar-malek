from harness import *
base="status:'open',createdAt:Date.now(),doneAt:null,doneDate:null,stage:'',due:'',notes:'',kind:'',client:'',pri:'blue',area:'side'"
with page(1300,800) as pg:
    pg.evaluate("""(async()=>{
      await write('pr_a',{title:'تاسك غلط',"""+base+""",planDate:today()},true);
      await write('pr_b',{title:'التاسك الصح',"""+base+""",planDate:today()},true)})()""")
    pg.wait_for_timeout(500)
    # quick-add day menu: no tomorrow / day after
    pg.evaluate("goView('today')"); pg.wait_for_timeout(300)
    pg.click("#qa-daybtn"); pg.wait_for_timeout(200)
    t=pg.evaluate("document.querySelector('.menu,[role=menu]')?.innerText||''")
    ok("بكره" not in t and "بعد بكره" not in t and "النهارده" in t and "يوم تاني" in t,f"day menu trimmed: {t!r}")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    # finished session -> change task
    pg.evaluate("startPomo('pr_a')"); pg.wait_for_timeout(300)
    pg.evaluate("finishPomo()"); pg.wait_for_timeout(800)
    ok(pg.evaluate("!!(pomo&&pomo.doneAt&&pomo.sesId)"),"finished session remembers its saved record")
    pg.click("[data-pomo-retask]"); pg.wait_for_timeout(200)
    pg.click("[data-retaskto=pr_b]"); pg.wait_for_timeout(600)
    ok(pg.evaluate("pomo.id")=="pr_b","bar now points at the new task")
    ok(pg.evaluate("sessions.some(s=>s.taskId==='pr_b')") and not pg.evaluate("sessions.some(s=>s.taskId==='pr_a')"),"saved session moved to the new task")
    pg.wait_for_timeout(900)
    r=pg.evaluate("(()=>{const s=document.querySelector('#side').getBoundingClientRect(),b=document.querySelector('#pomo').getBoundingClientRect();return [s.left,b.right,s.height,innerHeight]})()")
    ok(pg.evaluate("(()=>{const s=document.querySelector('#side').getBoundingClientRect(),b=document.querySelector('#pomo').getBoundingClientRect();return Math.abs(b.left-s.left)<=2&&Math.abs(b.right-s.right)<=2})()"),f"bar is inside the side list, not over the page {r}")
    ok(r[2]>=r[3]-60,f"sidebar keeps its full height {r}")
    pg.screenshot(path=S+"/pomoretask.png")
done()
