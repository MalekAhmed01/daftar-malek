# the week page when something could not be loaded (review of #223). Data that did not arrive is not «nothing yet»:
# the page says so, with a button that tries again. The device has no copy of its own here.
from harness import *
FALSE={"tasks":["أول مهمة","مفيش حاجة خلصت","تظهر الملاحظات"],"focus":["لا يوجد وقت تركيز","فاضل"],"routine":["لم يتم تعليم","جارٍ التحميل","/7"]}
BACK={"tasks":"#view .tb-bars","focus":"#view .tb-bars","routine":"#view .wrow"}
GOAL="goals=[{id:'g',on:'area:study',h:4}]"
def claimed(pg,col): t=pg.inner_text("#view"); return [x for x in FALSE[col] if x in t]
for store in ({},{"build":SB_BUILD}):   # the GitHub notebook, and an account
  for col in FALSE:
    with page(1280,800,**store) as pg:
        name=("account" if store else "GitHub")+", "+col; bt=f"#view [data-weekretry={col}]"
        if store:
            hit=lambda u:"/rest/v1/" in u and "eq."+col in u
            pg.route(hit,lambda r:r.fulfill(status=500,headers={"access-control-allow-origin":"*"},body="{}"))
        else: pg.gh.fail(500,"GET",col+r"\.json",times=None)
        pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('cache')).forEach(k=>localStorage.removeItem(k));trendMode='tasks'"); pg.reload()
        until(pg,"loaded"); pg.evaluate("goView('week')")
        ok(until(pg,f"arrived.{col}==='bad'"),f"{name}: the load failed")
        # each part that needs it says so, whichever chart is chosen
        for mode in ("tasks","focus"):
            pg.evaluate("m=>{%s;trendMode=m;render()}"%GOAL,mode); shown=pg.locator(f"#view [role=alert]:has([data-weekretry={col}])").count()
            ok(shown==1,f"{name}, {mode} chart: a failed load says so once, with a button ({shown})")
            ok(claimed(pg,col)==[],f"{name}, {mode} chart: nothing is claimed about it: {claimed(pg,col)}")
        pg.evaluate("m=>{trendMode=m;goals=[];render()}","focus" if col=="focus" else "tasks")
        # one tick made here is not the whole history
        if col=="routine":
            pg.evaluate("routCol.doc(today()).patch({done:{ward:true}},{done:'map'},{d:today(),done:{}})"); pg.wait_for_timeout(100)
            ok(pg.locator(bt).count()==1 and claimed(pg,col)==[],f"{name}: a tick made here is not taken for the data")
        # the server asked to wait: the button stays and a message says so
        pg.evaluate("()=>{clearTimeout(db.files.%s.retryT);db.until=Date.now()+60000}"%col); pg.click(bt)
        ok(pg.locator(bt).count()==1 and "تلقائي" in pg.inner_text(".toast"),f"{name}: told to wait, the button does not turn into an endless loading")
        pg.evaluate("db.until=0")
        if store: pg.unroute(hit)
        else: pg.gh.rules.clear()
        if pg.locator(bt).count(): pg.click(bt)   # its own next try is stopped above: only the button can bring it
        ok(until(pg,f"!document.querySelector('[data-weekretry]')&&!!document.querySelector('{BACK[col]}')"),f"{name}: the button brings it")
        pg.evaluate("c=>{weekFail(c);render()}",col); ok(pg.locator("[data-weekretry]").count()==0,f"{name}: a later failed try does not hide what is here")
done()
