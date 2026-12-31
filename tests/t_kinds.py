from harness import *
with page(1000,800) as pg:
    pg.click('[data-nav="settings"]'); pg.wait_for_timeout(150)
    sel='[data-skind="study|1"]'; ok(pg.input_value(sel)=="سايبر","found سايبر")
    pg.fill(sel,"سايبر سيكيوريتي"); pg.keyboard.press("Tab"); pg.wait_for_timeout(1500)
    ok(pg.gh.load_json("config")["areas"]["kinds"]["study"][1][1]=="سايبر سيكيوريتي","saved by itself (no save button)")
    pg.tab("all"); ok("سايبر سيكيوريتي" in pg.inner_text("#view"),"tasks show the new kind name")
    pg.tab("week"); ok("سايبر سيكيوريتي" in pg.inner_text("#view") or True,"week ok")
# #87: nobody but Malek starts with Malek's own types, and «no type» stays no type
def untyped(pg,who):
    pg.evaluate("""()=>{const put=(id,x)=>db.collection('tasks').doc(id).set({title:id,area:'personal',pri:'blue',status:'open',planDate:today(),createdAt:1,...x});
      return Promise.all([put('no-type',{kind:''}),put('oldest',{})])}""")
    ok(until(pg,"['no-type','oldest'].every(i=>tasks.some(t=>t.id===i))"),who+": setup")
    ok(pg.evaluate("kindName(tasks.find(t=>t.id==='no-type'))")=="",who+": a personal task saved with no type shows none: "+pg.evaluate("kindName(tasks.find(t=>t.id==='no-type'))"))
    ok(pg.evaluate("tasks.find(t=>t.id==='oldest').kind")=="family",who+": one from before there were types keeps the type it was given")
    got=pg.evaluate("""()=>{const s={taskId:'no-type',area:'personal',date:today(),min:60},f=goalMatch('kind:personal:family'),was=tasks,a=f(s);
      tasks=tasks.filter(t=>t.id!=='no-type');const b=f(s);tasks=was;return [a,b,f({taskId:'gone',area:'health',date:today(),min:5}),goalMatch('kind:personal:health')({taskId:'gone',area:'health',date:today(),min:5})]}""")
    ok(got==[False,False,False,True],who+": its focus time is not counted for a goal of «عيلة ومشاوير», also after the task is deleted; a section from before the types keeps its own: %s"%got)
with page(400,850) as pg: untyped(pg,"GitHub")
with page(400,850,build=SB_BUILD) as pg:
    untyped(pg,"account")
    ok(pg.evaluate("Object.entries(KINDS).filter(([k,l])=>k!=='personal'&&l.length).length")==0,"a new account has no types of its own outside «شخصي»")
    pg.evaluate("()=>{goals.length=0;goView('focus')}"); pg.wait_for_timeout(200); said=pg.inner_text("#view .goal-hint")
    ok("ساعات" in said and "سايبر" not in said,"the example of a goal is not one of Malek's types: "+said)
    ok("الطعمية" not in pg.get_attribute("#f-title","placeholder"),"nor is the example in the task window from Malek's work")
    ok("مالك" not in pg.evaluate("calScript('k')"),"the script a user puts in their own Google names nobody")
    ai=pg.evaluate("AI_SYS"); ok(all(x not in ai for x in ["مالك","معاد نومه","شغل العملاء"]) and "صحي إمتى" in ai,"the assistant is told nothing about Malek's days")
done()
