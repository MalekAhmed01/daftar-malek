# #12: opening the notebook drew the page once for every kind of data that arrived (34 times). What arrives together is drawn together.
from harness import *
# counted from the very first script: the notebook is first drawn from its saved copy, before the page has finished loading
COUNT="(()=>{let n=0;const d=Object.getOwnPropertyDescriptor(Element.prototype,'innerHTML');Object.defineProperty(Element.prototype,'innerHTML',{configurable:true,get(){return d.get.call(this)},set(x){if(this.id==='view')n++;d.set.call(this,x)}});window.__draws=()=>n})()"
for build,name in ((None,"GitHub"),(SB_BUILD,"account")):
    kw={"build":build} if build else {}
    with page(1280,900,init=COUNT,**kw) as pg:
        for v in ("today","notes","week"):
            pg.evaluate(f"goView('{v}')"); pg.wait_for_timeout(200); pg.reload(); pg.wait_for_function("typeof db!=='undefined'&&db&&loaded"); pg.wait_for_timeout(1500)
            n=pg.evaluate("__draws()"); ok(1<=n<=6,f"{name}, {v}: drawn {n} times while opening")
            ok(len(pg.inner_text("#view"))>40,f"{name}, {v}: and it is all there")
        pg.evaluate("goView('today')"); pg.wait_for_timeout(200)
        got=pg.evaluate("(async()=>{await write('tnow',{title:'مهمة مكتوبة الآن',area:'work',kind:'',pri:'blue',status:'open',planDate:today(),createdAt:1},true);return document.querySelector('#view').innerText.includes('مهمة مكتوبة الآن')})()"); ok(got,f"{name}: what is written here shows at once, not a moment later")
done()
