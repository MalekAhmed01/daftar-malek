# the money card of the analytics page: a month with daily transactions is counted from them, a month without keeps the sheets
from harness import *
M=testclock.today().isoformat()[:7]
for build in ("stage_full.html",SB_BUILD):
    with page(390,844,build=build) as pg:
        pg.set_default_timeout(5000); pg.wait_for_timeout(500)
        ok(until(pg,"arrived.ledger===true&&arrived.config===true&&arrived.moneymonths===true"),f"{build}: the money data arrived")
        pg.evaluate("""m=>{mnyOn=true;const p=mnyShift(m,-1);
          mnyM={[m]:{jobs:[{id:'j',price:900,paid:700}],exp:[{id:'e',amount:222,done:true}]},[p]:{jobs:[{id:'k',price:650,paid:650}],exp:[]}};
          ldW=[{id:'cash',name:'المحفظة',cur:'EGP',open:0}];
          ldM={[m]:{m,tx:[{id:'a',d:m+'-01',k:'inc',a:4321,w:'cash'},{id:'b',d:m+'-01',k:'exp',a:135,fee:5,w:'cash'},{id:'c',d:m+'-01',k:'lend',a:999,w:'cash'}]}};
          goView('analytics');anTab='month';render()}""",M)
        lead=pg.inner_text("#view [data-an='money'] .an-lead")
        ok("4,321" in lead and "140" in lead,f"{build}: this month comes from the transactions, a loan left out, the fee counted {lead!r}")
        ok("700" not in lead and "222" not in lead,f"{build}: the sheets of that month are not added again {lead!r}")
        pg.locator("#view [data-an='money'] [data-anpick]").nth(4).click()
        lead=pg.inner_text("#view [data-an='money'] .an-lead")
        ok("650" in lead,f"{build}: a month with no transactions keeps the sheets {lead!r}")
        pg.evaluate("arrived.ledger=undefined;render()")
        ok(pg.locator("#view [data-an='money'] .an-lead").count()==0,f"{build}: ledger not loaded is not an empty ledger")
done()
