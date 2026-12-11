from harness import *
# tmx5uzqdykwxg + tmx4emi4y0g8p: pick the step on the focus page; open the task from the timer
base="status:'open',createdAt:Date.now(),doneAt:null,doneDate:null,stage:'',due:'',notes:'',kind:'',client:'',pri:'blue',area:'side'"
with page(1100,900) as pg:
    pg.evaluate("""(async()=>{
      await write('ps_p',{title:'مشروع التركيز',"""+base+""",planDate:''},true);
      await write('ps_a',{title:'خطوة أ',"""+base+""",planDate:'',parentId:'ps_p'},true);
      await write('ps_b',{title:'خطوة ب',"""+base+""",planDate:today(),parentId:'ps_p'},true);
      await write('ps_c',{title:'خطوة ج',"""+base+""",planDate:'',parentId:'ps_p'},true);
      await write('ps_solo',{title:'تاسك لوحده',"""+base+""",planDate:today()},true)})()""")
    pg.wait_for_timeout(500); pg.evaluate("goView('focus')"); pg.wait_for_timeout(400)
    opts=pg.evaluate("[...document.querySelectorAll('#fs-task option')].map(o=>o.textContent)")
    ok("مشروع التركيز" in opts and "تاسك لوحده" in opts and not any("خطوة" in o for o in opts),f"main picker lists main tasks only: {opts}")
    pg.select_option("#fs-task","ps_p"); pg.wait_for_timeout(300)
    ok(pg.locator("#fs-sub").count()==1,"a second picker appears for a task with steps")
    so=pg.evaluate("[...document.querySelectorAll('#fs-sub option')].map(o=>o.textContent)")
    ok(so==["التاسك كله","خطوة أ","خطوة ب","خطوة ج"],f"step picker lists the open steps: {so}")
    ok(pg.evaluate("fsTask")=="ps_b","default step = the one planned for today")
    pg.select_option("#fs-sub","ps_c"); pg.wait_for_timeout(200)
    pg.evaluate("render()"); pg.wait_for_timeout(300)
    ok(pg.evaluate("fsTask")=="ps_c" and pg.input_value("#fs-sub")=="ps_c","chosen step survives a repaint")
    pg.screenshot(path=S+"/pomosub_idle.png",clip={"x":0,"y":0,"width":1100,"height":560})
    pg.select_option("#fs-task","ps_solo"); pg.wait_for_timeout(300)
    ok(pg.locator("#fs-sub").count()==0,"no step picker for a task without steps")
    # session on the step, then edit the task from the timer
    pg.select_option("#fs-task","ps_p"); pg.wait_for_timeout(200); pg.select_option("#fs-sub","ps_c"); pg.wait_for_timeout(200)
    pg.click("[data-fstart]"); pg.wait_for_timeout(400)
    ok(pg.evaluate("pomo&&pomo.id")=="ps_c","timer started on the chosen step")
    ok(pg.locator("[data-fsedit]").count()>=1,"running timer has «افتح التاسك»")
    pg.click("[data-fsedit]"); pg.wait_for_timeout(500)
    ok(pg.evaluate("editing&&editing.id")=="ps_c","the editor opens the task being focused")
    pg.screenshot(path=S+"/pomosub.png")
done()
