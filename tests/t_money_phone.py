# 25 Dec, six-section review: on a phone a job or an expense is one short row, its form opens on a press; the month is one line; English names stay whole
from harness import *
T=testclock.today(); M=T.isoformat()[:7]
prev=(T.replace(day=1)-__import__("datetime").timedelta(days=1)).isoformat()[:7]
SEED="""async([m,p])=>{mnyOn=true;ldTab='sheets';await db.collection('moneymonths').doc(m).set({m,avail:5000,jobs:[{id:'n1',name:'ريلز شهر',client:'عميل أول',price:9000,paid:4000},{id:'n2',name:'إعلان موشن <b>',client:'عميل تاني',price:3500,paid:3500},{id:'n3',name:'مونتاج حلقة بودكاست طويلة',client:'Client Three',price:12500,paid:0},{id:'n4',name:'',client:'',price:0,paid:0}],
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
        ok("570" in t[4] and "يوم 5" in t[4] and "مدفوع" in t[5],f"{mode}: an expense: amount, and its day or paid: {t[4]!r} {t[5]!r}")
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
# from the review: focus on the month arrows is not «busy», a deposit before the price shows, an owed job opens, focus is never lost
with page(390,844) as pg:
    pg.set_default_timeout(5000); pg.wait_for_timeout(500); pg.evaluate(SEED,[M,prev]); until(pg,"document.querySelectorAll('.mny-in tr[data-row]').length===6")
    pg.click('.mny-mn [data-mnymv="-1"]'); e=pg.locator(".mny-in").first.locator("tbody tr"); ok(e.bounding_box()["height"]>=40,f"an empty month's line has room {e.bounding_box()}")
    pg.evaluate("p=>db.collection('moneymonths').doc(p).set({m:p,avail:0,exp:[],jobs:[{id:'o1',name:'Old job',client:'',price:0,paid:500},{id:'o2',name:'إعلان قديم',client:'',price:900,paid:100}]})",prev)
    ok(until(pg,"document.querySelectorAll('.mny-in tr[data-row]').length===2"),"jobs that arrive while an arrow has the focus are shown")
    t=pg.locator('[data-mnyopen="job|o1"]').inner_text(); ok("500" in t,f"a deposit before the price is not hidden {t!r}")
    pg.click('.mny-mn [data-mnymv="1"]'); ok(prev[:4] in pg.locator('.mny-mn [data-mnymv="-1"]').get_attribute("aria-label"),"an arrow says which month it goes to")
    pg.click(f'.mny-owed [data-mnym="{prev}"]'); pg.wait_for_timeout(150); ok(pg.evaluate("mnyMonth")==prev and sees(pg,"job|o2|paid") and not sees(pg,"job|o1|paid") and pg.evaluate("(()=>{const r=document.querySelector('[data-mnyopen=\"job|o2\"]').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()"),"an owed job opens its own row, on the screen")
    pg.select_option("#mny-ms",M[:4]+"-11"); pg.click('.mny-mn [data-mnymv="1"]'); ok(pg.evaluate("document.activeElement.id")=="mny-ms","the last month: the focus moves to the list, not away")
    pg.select_option("#mny-ms",prev); d=pg.evaluate("[...document.querySelectorAll('.mny-in input[type=text]')].map(i=>[i.dir,getComputedStyle(i).textAlign])"); ok(d and all(x==["auto","right"] for x in d),f"text fields follow the direction of what is in them {d[:2]}")
done()
