# 25 Dec: the money page says first what is owed and what is due, across months, and its tables are cards on a phone.
from harness import *
T=testclock.today(); M=T.isoformat()[:7]
prev=(T.replace(day=1)-__import__("datetime").timedelta(days=1)).isoformat()[:7]
def seed(pg):
    pg.wait_for_timeout(500)
    pg.evaluate("""async([m,p,day])=>{await db.collection('moneymonths').doc(p).set({m:p,avail:0,exp:[],jobs:[{id:'o1',name:'إعلان قديم',client:'عميل <أ>',price:1000,paid:400}]});
      await db.collection('moneymonths').doc(m).set({m,avail:5000,jobs:[{id:'n1',name:'ريلز',client:'عميل ب',price:500,paid:500},{id:'n2',name:'مونتاج',client:'',price:300,paid:0}],
        exp:[{id:'e1',name:'نت',amount:200,day:day,done:false},{id:'e2',name:'إيجار',amount:900,day:1,done:false},{id:'e3',name:'مدفوع',amount:50,day:1,done:true}]})}""",[M,prev,min(T.day+1,31)])
    pg.wait_for_timeout(900); pg.evaluate("()=>{mnyOn=true;goView('money')}"); pg.wait_for_timeout(500)
with page(400,850) as pg:
    seed(pg)
    owed=pg.inner_text(".mny-owed")
    ok("900" in owed and "إعلان قديم" in owed and "مونتاج" in owed and "ريلز" not in owed,"owed to me, from every month: "+owed)
    ok(pg.locator(".mny-owed img").count()==0 and "عميل <أ>" in owed,"names stay text")
    due=pg.inner_text(".mny-due"); ok("إيجار" in due and "نت" in due and "مدفوع" not in due and due.index("إيجار")<due.index("نت"),"unpaid expenses by their day: "+due)
    ok(pg.locator(".mny-due .late").count()==(1 if T.day>1 else 0),"the ones past their day are marked")
    ok(pg.evaluate("[...document.querySelectorAll('.mny-in')].every(t=>t.closest('.hb-wrap').scrollWidth<=t.closest('.hb-wrap').clientWidth+1)"),"phone: no sideways scroll in the tables")
    ok(pg.evaluate("document.documentElement.scrollWidth<=401"),"nothing wider than the phone")
    pg.click(f".mny-owed [data-mnym='{prev}']"); pg.wait_for_timeout(300); ok(pg.evaluate("mnyMonth")==prev,"an owed line opens its month")
done()
