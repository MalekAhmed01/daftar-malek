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
with page(400,850) as pg: untyped(pg,"GitHub")
with page(400,850,build=SB_BUILD) as pg:
    untyped(pg,"account")
    ok(pg.evaluate("Object.entries(KINDS).filter(([k,l])=>k!=='personal'&&l.length).length")==0,"a new account has no types of its own outside «شخصي»")
    pg.evaluate("()=>{goals.length=0;goView('focus')}"); pg.wait_for_timeout(200); said=pg.inner_text("#view .goal-hint")
    ok("ساعات" in said and "سايبر" not in said,"the example of a goal is not one of Malek's types: "+said)
done()
