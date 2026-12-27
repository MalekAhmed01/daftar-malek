# 25 Dec: the money page says first what is owed and what is due, across months, and its tables are cards on a phone.
from harness import *
T=testclock.today(); M=T.isoformat()[:7]
prev=(T.replace(day=1)-__import__("datetime").timedelta(days=1)).isoformat()[:7]
def seed(pg):
    pg.wait_for_timeout(500)
    pg.evaluate("""async([m,p,day])=>{await db.collection('moneymonths').doc(p).set({m:p,avail:0,exp:[],jobs:[{id:'o1',name:'إعلان قديم',client:'عميل <أ>',price:1000,paid:400}]});
      await db.collection('moneymonths').doc(m).set({m,avail:5000,jobs:[{id:'n1',name:'ريلز',client:'عميل ب',price:500,paid:500},{id:'n2',name:'مونتاج',client:'',price:300,paid:0}],
        exp:[{id:'e1',name:'نت',amount:200,day:day,done:false},{id:'e2',name:'إيجار',amount:900,day:1,done:false},{id:'e3',name:'مدفوع',amount:50,day:1,done:true}]})}""",[M,prev,min(T.day+1,31)])
    pg.wait_for_timeout(900); pg.evaluate("()=>{mnyOn=true;ldTab='sheets';goView('money')}"); pg.wait_for_timeout(500)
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
SEED="""async([m,p])=>{mnyOn=true;ldTab='sheets';await db.collection('moneymonths').doc(m).set({m,avail:5000,jobs:[{id:'n1',name:'ريلز شهر',client:'عميل أول',price:9000,paid:4000},{id:'n2',name:'إعلان موشن <b>',client:'عميل تاني',price:3500,paid:3500},{id:'n3',name:'مونتاج حلقة بودكاست طويلة',client:'Client Three',price:12500,paid:0},{id:'n4',name:'',client:'',price:0,paid:0}],
  exp:[{id:'e1',name:'Internet',amount:570,day:5,done:false},{id:'e2',name:'إيجار',amount:4000,day:1,done:true}]});goView('money')}"""
# names: an English one starts at the right like the rest, and is cut at its end
NAMES="""()=>[...document.querySelectorAll('.mny-who>*,.mny-open .mny-who>*')].filter(e=>e.offsetParent&&e.textContent).map(e=>{const r=document.createRange();r.selectNodeContents(e);const t=r.getBoundingClientRect(),b=e.getBoundingClientRect();return {t:e.textContent,cut:t.width>b.width+1,right:Math.round(b.right-t.right),left:Math.round(t.left-b.left)}})"""
for w in (1280,390):
    with page(w,844) as pg:
        pg.wait_for_timeout(500); pg.evaluate(SEED,[M,prev]); until(pg,"document.querySelectorAll('.mny-in tr[data-row]').length===6"); pg.evaluate("()=>{const d=mnyM[today().slice(0,7)];d.jobs.push({id:'n5',name:'Podcast episode editing with subtitles, chapters, three short reels and a trailer for the whole second season',client:'A very long English client name that goes on and on until the end of the row and after it, and then some more words',price:100,paid:0});render()}"); pg.wait_for_timeout(200)
        N=pg.evaluate(NAMES); en=[n for n in N if n["t"][:1].isascii()]
        ok(any(n["t"]=="Client Three" and not n["cut"] for n in N),f"{w}: the client's name is whole"); ok(len(en)>=4 and all(abs(n["right"])<=2 for n in N if not n["cut"]),f"{w}: names start at the right {[n for n in N if abs(n['right'])>2]}")
        ok(any(n["cut"] for n in en) and all(abs(n["left"])<=2 for n in en if n["cut"]),f"{w}: a long English name shows its start {[n for n in en if n['cut']]}")
        if w==1280: ok(pg.locator(".mny-open:visible").count()==0 and pg.locator(".mny-in .mny-i:visible").count()>10 and pg.locator(".mny-tabs [data-mnym]:visible").count()==12 and pg.locator(".mny-mn").is_hidden(),"computer: the tables and the twelve months are as they were")
done()
