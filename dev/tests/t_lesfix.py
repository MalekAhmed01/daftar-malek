from harness import *
with page(1100,900) as pg:
    # a course with one lesson, put in today, ticked, unticked, «+ النهارده» again: one task only
    pg.evaluate("""write('tc1',{title:'كورس افتر',area:'study',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,
      course:{chapters:[{id:'ch1',t:'',lessons:[{id:'l1',t:'04 Transformations',done:false,doneDate:null},{id:'l2',t:'05 Track Matte',done:false,doneDate:null}]}]}},true)""")
    pg.wait_for_timeout(200); pg.evaluate("goView('project:tc1')"); pg.wait_for_timeout(150)
    les=lambda: pg.evaluate("tasks.filter(t=>t.lessonOf==='tc1'&&t.lesson==='ch1|l1').map(t=>({s:t.status,p:t.planDate}))")
    pg.click('.c-lw [data-lestoday="tc1|ch1|l1"]'); pg.wait_for_timeout(200)
    ok(les()==[{"s":"open","p":pg.evaluate("today()")}],"+ النهارده makes one task")
    pg.click('[data-les="tc1|ch1|l1"]'); pg.wait_for_timeout(300)
    ok(les()[0]["s"]=="done","ticking the lesson ticks its task")
    pg.click('[data-les="tc1|ch1|l1"]'); pg.wait_for_timeout(300)
    ok(les()[0]["s"]=="open","unticking the lesson reopens its task")
    for _ in range(3):
        pg.click('.c-lw [data-lestoday="tc1|ch1|l1"]'); pg.wait_for_timeout(200)
    ok(len(les())==1,"pressing «+ النهارده» again and again: still one task "+str(les()))
    # an old done task with the lesson open again (how the copies happened): reopened, not copied
    pg.evaluate("write(tasks.find(t=>t.lesson==='ch1|l1').id,{status:'done',doneDate:today(),doneAt:Date.now(),planDate:''})"); pg.wait_for_timeout(200); pg.evaluate("render()")
    pg.click('.c-lw [data-lestoday="tc1|ch1|l1"]'); pg.wait_for_timeout(250)
    ok(les()==[{"s":"open","p":pg.evaluate("today()")}],"done task is reopened for today, no copy")
    # subtasks: open stays while here, closed after leaving
    pid=pg.evaluate("(tasks.find(t=>!t.parentId&&isOpen(t)&&t.area==='side'&&subsOf(t.id).length)||{}).id")
    pg.tab("area:side"); pg.click(f'[data-expand="{pid}"]'); pg.wait_for_timeout(150)
    ok(pg.get_attribute(f'[data-expand="{pid}"]',"aria-expanded")=="true","subtasks open on tap")
    pg.evaluate("render()"); ok(pg.get_attribute(f'[data-expand="{pid}"]',"aria-expanded")=="true","stay open while on the page")
    pg.tab("today"); pg.tab("area:side")
    ok(pg.get_attribute(f'[data-expand="{pid}"]',"aria-expanded")=="false","closed again after coming back")
    pg.click(f'[data-expand="{pid}"]'); pg.wait_for_timeout(100); pg.reload(); pg.wait_for_timeout(800); pg.tab("area:side")
    ok(pg.get_attribute(f'[data-expand="{pid}"]',"aria-expanded")=="false","closed after reopening the notebook")
done()
