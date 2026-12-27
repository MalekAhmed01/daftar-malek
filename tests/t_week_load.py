# the week tab and the 30-day charts when something could not be loaded (review of #223). Data that did not arrive is not «nothing yet»:
# the page says so, with a button that tries again. The device has no copy of its own here.
from harness import *
FALSE={"tasks":["أول مهمة","مفيش حاجة خلصت","تظهر الملاحظات"],"focus":["لا يوجد وقت تركيز","فاضل"],"routine":["من 14","لا توجد عادات","جارٍ التحميل"]}
# what shows when it is here
BACK={"tasks":"!!document.querySelector('#view .dnav')","focus":"!!document.querySelector('#view .goal')","routine":"!!document.querySelector('#view .an-hab')"}
# removed as the page opens: removed before a reload, the page that is closing could still save it again
NO_COPY="Object.keys(localStorage).filter(k=>k.includes('cache')).forEach(k=>localStorage.removeItem(k))"
GOAL="goals=[{id:'g',on:'area:study',h:4}]"
# the routine is on the 30-day tab, where the other cards have their own loading: only its own card is read
def claimed(pg,col): t=pg.inner_text("#view [data-an=habits]" if col=="routine" else "#view"); return [x for x in FALSE[col] if x in t]
for store in ({},{"build":SB_BUILD}):   # the GitHub notebook, and an account
  for col in FALSE:
    with page(1280,800,init=NO_COPY,**store) as pg:
        name=("account" if store else "GitHub")+", "+col; bt=f"#view [data-weekretry={col}]"
        if store:
            hit=lambda u:"/rest/v1/" in u and "eq."+col in u
            pg.route(hit,lambda r:r.fulfill(status=500,headers={"access-control-allow-origin":"*"},body="{}"))
        else: pg.gh.fail(500,"GET",col+r"\.json",times=None)
        pg.reload()
        until(pg,"loaded"); pg.evaluate("c=>{goView('week');if(c==='routine'){anTab='month';render()}}",col)
        ok(until(pg,f"arrived.{col}==='bad'"),f"{name}: the load failed")
        # the part that needs it says so
        pg.evaluate("()=>{%s;render()}"%GOAL); shown=pg.locator(f"#view [role=alert]:has([data-weekretry={col}])").count()
        ok(shown==1,f"{name}: a failed load says so once, with a button ({shown})")
        ok(claimed(pg,col)==[],f"{name}: nothing is claimed about it: {claimed(pg,col)}")
        if col=="tasks":
            pg.evaluate("anTab='month';render()"); ok(pg.locator("#view [data-an=insights]").count()==0,f"{name}: no wider look without the tasks")
            pg.evaluate("anTab='week';render()")
        if col!="focus": pg.evaluate("()=>{goals=[];render()}")
        # one tick made here is not the whole history
        if col=="routine":
            pg.evaluate("routCol.doc(today()).patch({done:{ward:true}},{done:'map'},{d:today(),done:{}})"); pg.wait_for_timeout(100)
            ok(pg.locator(bt).count()==1 and claimed(pg,col)==[],f"{name}: a tick made here is not taken for the data")
        # the server asked to wait: the button stays and a message says so
        pg.evaluate("()=>{clearTimeout(db.files.%s.retryT);db.until=Date.now()+60000}"%col); pg.click(bt)
        ok(pg.locator(bt).count()==1 and "تلقائي" in pg.inner_text(".toast"),f"{name}: told to wait, the button does not turn into an endless loading")
        # its own next try is stopped above, so only the button can bring it. The answer is held until the loading text has been looked at:
        # nothing here depends on how fast the machine is
        pg.evaluate("c=>{const f=db.fetch.bind(db);db.fetch=n=>n===c?new Promise(r=>{window.letGo=r}).then(()=>f(n)):f(n);db.until=0}",col)
        if store: pg.unroute(hit)
        else: pg.gh.rules.clear()
        pg.click(bt)
        ok(pg.locator(bt).count()==0 and "جارٍ التحميل" in pg.inner_text("#view"),f"{name}: pressed, it says that it is loading")
        pg.evaluate("letGo()")
        ok(until(pg,f"arrived.{col}===true&&{BACK[col]}"),f"{name}: the button brings it")
        pg.evaluate("c=>{weekFail(c);render()}",col); ok(pg.locator(bt).count()==0,f"{name}: a later failed try does not hide what is here")
done()
