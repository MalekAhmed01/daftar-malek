# 29 Dec, from our review of the money ledger (#253): an edit here keeps what another device changed, a wallet that is gone is not counted as pounds,
# a wallet with rows is not deleted, and an import finds a row corrected in the other app and a wallet renamed here.
from ledger_kit import *
def run(build):
    with page(390,844,build=build) as pg:
        fresh(pg); pick(pg,[row(1,"أ","مصروف","-5",note="بقالة",cat="طعام"),row(2,"د","دخل","20",cur="USD")]); go(pg); r=[x for x in rows(pg) if x["note"]=="بقالة"][0]; L=lambda js:pg.evaluate(js)
        # a row: the other device changes the note while the form is open here
        pg.click(f'[data-ldrow="{M}|{r["id"]}"]'); pg.evaluate("([m,id])=>ldPatch(m,[{id,note:'من الجهاز الآخر'}])",[M,r["id"]]); pg.fill("#ld-amt","6"); shut(pg)
        x=[x for x in rows(pg) if x["id"]==r["id"]][0]; ok((x["a"],x["note"])==(6,"من الجهاز الآخر"),f"{build}: both changes to a row stay {x}")
        # the same when it moves to another month
        pg.click(f'[data-ldrow="{M}|{r["id"]}"]'); pg.evaluate("([m,id])=>ldPatch(m,[{id,note:'مرة ثانية'}])",[M,r["id"]]); pg.fill("#ld-d",OLD+"-10"); shut(pg); until(pg,f"((ldM['{OLD}']||{{}}).tx||[]).length===1")
        x=L(f"ldM['{OLD}'].tx[0]"); ok((x["a"],x["note"],x["d"])==(6,"مرة ثانية",OLD+"-10"),f"{build}: also when it moves to another month {x}")
        # a wallet: renamed here, its opening balance changed there
        L("ldTab='wal';render()"); w=L("ldW.find(w=>w.name==='أ').id"); pg.click(f'[data-ldwal="{w}"]'); pg.evaluate("id=>ldPatchWallets([{id,open:500}])",w); pg.fill("#ld-wname","محفظتي"); pg.click("#ld-wsave"); until(pg,"ldW.some(w=>w.name==='محفظتي')")
        ok(pg.evaluate("id=>ldW.find(w=>w.id===id).open",w)==500,f"{build}: a new name keeps the opening balance of the other device")
        # a wallet that got a row after its window opened is not deleted
        L("ldPatchWallets([{id:'usd2',name:'فارغة',cur:'USD',open:0,_add:9}]).then(render)"); pg.click('[data-ldwal="usd2"]'); pg.evaluate("m=>ldPatch(m,[{id:'z1',d:m+'-01',k:'exp',a:20,w:'usd2',at:1,_add:0}])",M); pg.click("#ld-wdel"); pg.wait_for_timeout(200)
        ok(L("ldW.some(w=>w.id==='usd2')") and "معاملات" in pg.inner_text("#toast"),f"{build}: a wallet with rows stays")
        # and one that is gone all the same: its dollars are not pounds
        s=pg.evaluate("m=>ldSum(m).out",M); L("ldPatchWallets([{id:'usd2',_del:true}]).then(()=>{ldTab='tx';mnyMonth=today().slice(0,7);render()})"); pg.wait_for_timeout(200)
        ok(pg.evaluate("m=>ldSum(m).out",M)==s and "المحافظ المحذوفة" in pg.inner_text("#mny"),f"{build}: rows of a wallet that is gone are left out of the sums, and it says so")
        # an import: a word corrected in the other app
        n=len(rows(pg)); pick(pg,[row(3,"أ","مصروف","-70",note="كهربا")]); ok("جديدة:" not in pg.inner_text("#ldimp") and L("ldPlan.wallets.length")==0,f"{build}: a wallet renamed here is known in the file"); go(pg)
        pick(pg,[row(3,"أ","مصروف","-70",note="كهرباء")]); ok(L("[ldPlan.rows.length,ldPlan.same.length]")==[0,1] and pg.locator("#ld-imp-go").is_disabled(),f"{build}: a corrected row is asked about, not added twice"); pg.keyboard.press("Escape"); ok(len(rows(pg))==n+1,"setup")
        # dollars of the same account name do not go into the renamed pound wallet
        pick(pg,[row(4,"أ","دخل","9",cur="USD"),row(5,"أ","دخل","8")]); go(pg); got=pg.evaluate("m=>ldM[m].tx.filter(r=>r.a===9||r.a===8).map(r=>[r.a,ldCur(r.w)]).sort()",M); ok(got==[[8,"EGP"],[9,"USD"]],f"{build}: each currency in its own wallet {got}")
        # a stray quote in the middle of a word loses nothing; one that never closes is a broken file
        pick(pg,[row(6,"أ","مصروف","-31",note='شاشة 24"'),row(7,"أ","مصروف","-32")]); ok(L("ldPlan.rows.length")==2,f"{build}: a quote inside a word loses no line {L('ldPlan')}"); pg.keyboard.press("Escape")
        ok(L("ldPlanFile(%s)===null"%json.dumps(csv([row(8,"أ","مصروف","-33"),row(9,"أ","مصروف","-34",note='"ناقص')]).decode())),f"{build}: a quote that never closes is a file that cannot be read")
        # a month larger than the server takes
        big=[row(100+i,"أ","مصروف",str(-1-i),note="ن"*100) for i in range(900)]; pick(pg,big); ok(L("ldPlan.big.length")==1 and pg.locator("#ld-imp-go").is_disabled(),f"{build}: a month too large is refused before anything is added")
for b in ("stage_full.html",SB_BUILD): run(b)
# a restore file: its wallets join the account's own
with page(390,844,build=SB_BUILD) as pg:
    fresh(pg); pg.evaluate("ldPatchWallets([{id:'mine',name:'لي',cur:'EGP',open:1,_add:0}])"); until(pg,"!db.busy()")
    pg.evaluate("btAddRows({config:{wallets:{list:[{id:'usdx',name:'دولار',cur:'USD',open:3},{id:'bad',name:'x',cur:'XXX'}]}},ledger:{'%s':{m:'%s',tx:[{id:'q1',d:'%s-01',k:'exp',a:20,w:'usdx'}]}}},()=>{})"%(M,M,M)); pg.wait_for_timeout(300)
    ok(until(pg,"ldW.length===2") and pg.evaluate("ldW.map(w=>w.id).join()")=="mine,usdx" and pg.evaluate("ldCur('usdx')")=="USD",f"a restored file brings its wallets {pg.evaluate('ldW')}")
done()
