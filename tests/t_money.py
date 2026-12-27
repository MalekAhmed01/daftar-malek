# 9 Dec: money add-on built like the owner's two sheets (income per month, expenses per month, year summary). Off by default.
import sys
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
AX=open(S+"/npmm/node_modules/axe-core/axe.min.js",encoding="utf8").read()  # npm i axe-core inside tests/npmm (see README)
def fill(pg,key,v):
    pg.fill('[data-mf="%s"]'%key,str(v)); pg.dispatch_event('[data-mf="%s"]'%key,"change"); pg.wait_for_timeout(250)
with page(1280,800,build=B) as pg:
    pg.wait_for_timeout(600)
    ok(pg.evaluate("mnyOn")==False,"off by default")
    pg.evaluate("ldTab='sheets'")   # 26 Dec: the page opens on the ledger, the sheets are its third tab
    ok(pg.locator('[data-nav="money"]').count()==0,"no menu entry while off")
    pg.tab("settings"); pg.wait_for_timeout(300)
    pg.check("#mny-on"); pg.wait_for_timeout(500)
    ok(pg.evaluate("mnyOn")==True,"switch turns it on")
    pg.evaluate("goView('money')"); pg.wait_for_timeout(400)
    heads=pg.evaluate("[...document.querySelectorAll('#mny h2')].map(h=>h.textContent)"); print(heads)
    ok(any("الدخل" in h for h in heads) and any("المصاريف" in h for h in heads) and any("ملخص السنة" in h for h in heads),"three parts like the sheets: income, expenses, year summary")
    ok(pg.locator(".mny-tabs [data-mnym]").count()==12,"12 month tabs")
    # income: a job, price 400 paid 200, charity 15% of paid = 30
    pg.click('[data-mnyadd="job"]'); pg.wait_for_timeout(400)
    jid=pg.evaluate("mnyDoc(mnyMonth||today().slice(0,7)).jobs[0].id")
    fill(pg,"job|%s|name"%jid,"Software Update"); fill(pg,"job|%s|client"%jid,"Acme"); fill(pg,"job|%s|price"%jid,400); fill(pg,"job|%s|paid"%jid,200)
    s=pg.evaluate("mnyIncome(mnyMonth||today().slice(0,7))"); print(s)
    ok(s["work"]==400 and s["paid"]==200 and s["left"]==200 and abs(s["ch"]-30)<1e-9 and abs(s["after"]-370)<1e-9,"income summary: work 400, paid 200, left 200, charity 15% of paid = 30, after charity 370")
    ok("٣٠" in pg.inner_text('[data-calc="ch|%s"]'%jid) or "30" in pg.inner_text('[data-calc="ch|%s"]'%jid),"row shows its charity")
    pg.fill("#mny-ch","10"); pg.dispatch_event("#mny-ch","change"); pg.wait_for_timeout(400)
    ok(abs(pg.evaluate("mnyIncome(mnyMonth||today().slice(0,7)).ch")-20)<1e-9,"charity rate is editable (10% → 20)")
    # expenses
    pg.click('[data-mnyadd="exp"]'); pg.wait_for_timeout(400)
    eid=pg.evaluate("mnyDoc(mnyMonth||today().slice(0,7)).exp[0].id")
    fill(pg,"exp|%s|name"%eid,"Internet"); fill(pg,"exp|%s|amount"%eid,570); fill(pg,"exp|%s|day"%eid,1)
    pg.click('[data-mnyadd="exp"]'); pg.wait_for_timeout(400)
    eid2=pg.evaluate("mnyDoc(mnyMonth||today().slice(0,7)).exp[1].id")
    fill(pg,"exp|%s|name"%eid2,"Adobe"); fill(pg,"exp|%s|amount"%eid2,500); fill(pg,"exp|%s|day"%eid2,9)
    pg.check('[data-mf="exp|%s|done"]'%eid); pg.dispatch_event('[data-mf="exp|%s|done"]'%eid,"change"); pg.wait_for_timeout(300)
    fill(pg,"doc|%s|avail"%pg.evaluate("mnyMonth||today().slice(0,7)"),2600)
    e=pg.evaluate("mnyExpense(mnyMonth||today().slice(0,7))"); print(e)
    ok(e["total"]==1070 and e["paid"]==570 and e["avail"]==2600 and e["left"]==2030,"expense summary: paid 570, available 2600 → left 2030")
    # saved to the month doc
    ok(pg.evaluate("Object.keys((db.files['moneymonths']||{docs:{}}).docs).length")==1,"one doc per month in moneymonths")
    # reload keeps it
    pg.reload(); pg.wait_for_timeout(1500); pg.evaluate("ldTab='sheets';goView('money')"); pg.wait_for_timeout(500)
    ok(pg.evaluate("mnyDoc(today().slice(0,7)).jobs.length")==1 and pg.evaluate("mnyDoc(today().slice(0,7)).exp.length")==2,"kept after reload")
    # next month: copy expenses
    nm=pg.evaluate("mnyShift(today().slice(0,7),1)")
    pg.evaluate("mnyMonth=mnyShift(today().slice(0,7),1);render()"); pg.wait_for_timeout(300)
    ok(pg.locator("[data-mnycopy]").count()==1,"next month offers «copy previous month's expenses»")
    pg.click("[data-mnycopy]"); pg.wait_for_timeout(500)
    ok(pg.evaluate("mnyDoc(mnyMonth).exp.length")==2 and pg.evaluate("mnyDoc(mnyMonth).exp.every(x=>!x.done)"),"copied 2 expenses, none marked paid")
    # delete with undo
    did=pg.evaluate("mnyDoc(mnyMonth).exp[0].id")
    pg.click('[data-mnydel="exp|%s"]'%did); pg.wait_for_timeout(300)
    ok(pg.evaluate("mnyDoc(mnyMonth).exp.length")==1,"row removed")
    pg.evaluate("mnyMonth=''; render()"); pg.wait_for_timeout(200)
    pg.screenshot(path=S+"/money_laptop.png")
    pg.evaluate(AX)
    r=pg.evaluate("axe.run({include:[['#view']]},{runOnly:['wcag2a','wcag2aa','wcag21aa']}).then(r=>r.violations.map(v=>v.id+':'+v.nodes.length))")
    ok(r==[],"axe: no violations %s"%r)
    if r: print(pg.evaluate("axe.run({include:[['#view']]},{runOnly:['wcag2aa','wcag2a']}).then(r=>r.violations.flatMap(v=>v.nodes.map(n=>v.id+' '+n.html.slice(0,100))))"))
    pg.tab("settings"); pg.uncheck("#mny-on"); pg.wait_for_timeout(400)
    ok(pg.locator('[data-nav="money"]').count()==0,"turning it off hides the entry")
    ok(pg.evaluate("mnyDoc(today().slice(0,7)).jobs.length")==1,"…and keeps the data")
with page(390,800,build=B) as pg:
    pg.wait_for_timeout(600)
    pg.evaluate("ldTab='sheets';mnyOn=true;mnyCfg={charity:15};const m=today().slice(0,7);mnyM[m]={m,avail:2600,jobs:[{id:'a',name:'Software Update',client:'Acme',price:400,paid:200,gave:false,note:''}],exp:[{id:'e1',name:'Internet',amount:570,day:1,done:true,note:''},{id:'e2',name:'Adobe',amount:500,day:9,done:false,note:'ابعت الفلوس'}]};goView('money')"); pg.wait_for_timeout(500)
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),"no page-level horizontal scroll on a phone")
    pg.screenshot(path=S+"/money_phone.png",full_page=True)
done()
