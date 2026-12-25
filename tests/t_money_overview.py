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
# 25 Dec, six-section review: on a phone a job or an expense is one short row, its form opens on a press; the month is one line; English names stay whole
SEED="""async([m,p])=>{mnyOn=true;await db.collection('moneymonths').doc(m).set({m,avail:5000,jobs:[{id:'n1',name:'ريلز شهر',client:'عميل أول',price:9000,paid:4000},{id:'n2',name:'إعلان موشن <b>',client:'عميل تاني',price:3500,paid:3500},{id:'n3',name:'مونتاج حلقة بودكاست طويلة',client:'Client Three',price:12500,paid:0},{id:'n4',name:'',client:'',price:0,paid:0}],
  exp:[{id:'e1',name:'Internet',amount:570,day:5,done:false},{id:'e2',name:'إيجار',amount:4000,day:1,done:true}]});goView('money')}"""
sees=lambda pg,k:pg.locator(f'[data-mf="{k}"]').is_visible()
for mode in ("light","dark"):
    with page(390,844,mode) as pg:
        pg.set_default_timeout(5000); pg.wait_for_timeout(500); pg.evaluate(SEED,[M,prev]); until(pg,"document.querySelectorAll('.mny-in tr[data-row]').length===6")
        rows=pg.locator(".mny-open:visible"); ok(rows.count()==6 and pg.locator(".mny-in .mny-i:visible, .mny-in .mny-ck:visible").count()==0,f"{mode}: every job and expense is a short row, no open form")
        hs=pg.evaluate("[...document.querySelectorAll('.mny-in tr[data-row]')].map(r=>Math.round(r.getBoundingClientRect().height))"); ok(all(44<=h<=76 for h in hs),f"{mode}: short, and easy to press {hs}")
        t=[rows.nth(i).inner_text() for i in range(6)]
        ok("ريلز شهر" in t[0] and "عميل أول" in t[0] and "5,000" in t[0] and "الباقي" in t[0],f"{mode}: the row says the name, the client and what is left: {t[0]!r}")
        ok("مدفوع" in t[1] and "3,500" in t[1] and "<b>" in t[1],f"{mode}: a paid one says so, and a name stays text: {t[1]!r}"); ok("بدون اسم" in t[3],f"{mode}: a row without a name can still be found: {t[3]!r}")
        ok("570" in t[4] and "5" in t[4] and "مدفوع" in t[5],f"{mode}: an expense: amount, and its day or paid: {t[4]!r} {t[5]!r}")
        ok(pg.evaluate("document.documentElement.scrollHeight")<2400,f"{mode}: the page is no longer four screens of forms ({pg.evaluate('document.documentElement.scrollHeight')}px)")
        b=pg.locator('.mny-open[data-mnyopen="job|n1"]'); b.click()
        ok(b.get_attribute("aria-expanded")=="true" and sees(pg,"job|n1|price") and not sees(pg,"job|n3|price"),f"{mode}: a press opens that row's form only")
        pg.fill('[data-mf="job|n1|paid"]',"8000"); pg.press('[data-mf="job|n1|paid"]',"Tab"); ok(until(pg,"document.querySelector('[data-mnyopen=\"job|n1\"]').innerText.includes('1,000')"),f"{mode}: the row follows what is typed")
        ok(sees(pg,"job|n1|price"),f"{mode}: and stays open"); pg.evaluate("render()"); ok(sees(pg,"job|n1|price"),f"{mode}: also after a redraw")
        # leaving a field by pressing another row: that press counts
        pg.fill('[data-mf="job|n1|paid"]',"9000"); pg.locator('.mny-open[data-mnyopen="job|n3"]').click(); ok(until(pg,"mnyDoc(mnyMonth||today().slice(0,7)).jobs[0].paid===9000") and sees(pg,"job|n3|price"),f"{mode}: one press saves the field and opens the other row")
        b.click(); ok(b.get_attribute("aria-expanded")=="false" and not sees(pg,"job|n1|price"),f"{mode}: a second press closes it")
        pg.click('[data-mnyadd="exp"]'); ok(until(pg,"(document.activeElement.dataset.mf||'').startsWith('exp|r')&&document.activeElement.offsetParent"),f"{mode}: a new row opens ready to type"); ok(pg.locator(".mny-in tr.open").count()==1,f"{mode}: and the ones open before are short again")
        # the month: one line
        top=pg.locator(".mny-top").bounding_box(); ok(top["height"]<=48,f"{mode}: the month takes one line {top}")
        lab=lambda:pg.evaluate("document.querySelector('#mny-ms').selectedOptions[0].textContent+' '+document.querySelector('#mny-ms').value")
        ok(M in lab() and pg.locator(".mny-tabs").is_hidden(),f"{mode}: it names this month {lab()}")
        pg.click('.mny-mn [data-mnymv="-1"]'); ok(pg.evaluate("mnyMonth")==prev and prev in lab(),f"{mode}: the arrow goes to the month before, across years too"); pg.click('.mny-mn [data-mnymv="1"]'); ok(M in lab(),f"{mode}: and back")
        y=str(int(M[:4])-1)+"-03"; pg.select_option("#mny-ms",y); ok(pg.evaluate("mnyMonth")==y and y in lab(),f"{mode}: a far month is picked from the list")
        ok(pg.evaluate("document.activeElement.id")=="mny-ms",f"{mode}: the keyboard stays on it"); pg.select_option("#mny-ms",M[:4]+"-12"); ok(pg.locator('.mny-mn [data-mnymv="1"]').is_disabled(),f"{mode}: no month after this year")
        ok(pg.evaluate("document.documentElement.scrollWidth<=391"),f"{mode}: nothing wider than the phone")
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
