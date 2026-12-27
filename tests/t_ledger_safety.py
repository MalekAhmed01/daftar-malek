# money ledger, from the full review: a row is never moved to a wallet it was not in, what has not loaded is not empty, another currency is
# never counted as pounds, an edit keeps what it did not change, nothing comes back or twice, and a wrong import can be taken back
from harness import *
T=testclock.today().isoformat(); M=T[:7]; D=M+"-01"
HEAD="#,التاريخ,الحساب,العملة/الأصل,نوع المعاملة,التصنيف,البيان / الوصف,المستفيد / الدافع,رسوم التحويل,المبلغ"
def row(n,acc,typ,amt,cur="EGP",note="",who="",cat=""): return f"{n},{D},{acc},{cur},{typ},{cat},{note},{who},,{amt}"
def csv(rows): return ("﻿تقرير\n"+HEAD+"\n"+"\n".join(rows)+"\n").encode()
def pick(pg,rows):
    pg.set_input_files("#ld-file",files=[{"name":"t.csv","mimeType":"text/csv","buffer":csv(rows)}]); until(pg,"!document.getElementById('ldimp').hidden")
def go(pg): pg.click("#ld-imp-go"); until(pg,"document.getElementById('ldimp').hidden")
rows=lambda pg:pg.evaluate("m=>((ldM[m]||{}).tx||[])",M)
bals=lambda pg:pg.evaluate("Object.fromEntries(ldWallets().map(w=>[w.name,ldBalance(w.id)]))")
def fresh(pg): pg.set_default_timeout(5000); pg.wait_for_timeout(500); pg.evaluate("mnyOn=true;goView('money')")
def add(pg,amt):
    pg.click("#ld-add"); pg.fill("#ld-amt",amt); pg.click("#ld-save"); until(pg,"document.getElementById('ldov').hidden")
def openrow(pg,i=0): r=rows(pg)[i]; pg.click(f'[data-ldrow="{M}|{r["id"]}"]')
for build in ("stage_full.html",SB_BUILD):
    with page(390,844,build=build) as pg:
        fresh(pg)
        # one side only
        pick(pg,[row(1,"أ","دخل","100"),row(2,"ب","تحويل","40",note="وارد")]); go(pg)
        i=[r["k"] for r in rows(pg)].index("move"); openrow(pg,i)
        ok(pg.input_value("#ld-w")=="",f"{build}: the missing side stays empty")
        pg.fill("#ld-note","ملاحظة جديدة"); pg.click("#ld-save"); until(pg,"document.getElementById('ldov').hidden")
        ok(bals(pg)=={"أ":100,"ب":40},f"{build}: editing its note moves no money {bals(pg)}")
        # what an edit does not change is kept
        pick(pg,[row(3,"أ","مصروف","-5",note="بقالة",who="البائع",cat="طعام")]); go(pg)
        i=[r["note"] for r in rows(pg)].index("بقالة"); openrow(pg,i); pg.fill("#ld-amt","6"); pg.click("#ld-save"); until(pg,"document.getElementById('ldov').hidden")
        r=[r for r in rows(pg) if r["note"]=="بقالة"][0]; ok(r["a"]==6 and r["who"]=="البائع",f"{build}: the payee stays {r}")
        # deleted elsewhere while open
        openrow(pg,[r["note"] for r in rows(pg)].index("بقالة")); n=len(rows(pg))
        pg.evaluate("([m,id])=>{ldM[m]={m,tx:ldM[m].tx.filter(r=>r.id!==id)}}",[M,r["id"]]); pg.click("#ld-save")
        ok(until(pg,"!document.getElementById('ld-err').hidden") and len(rows(pg))==n-1,f"{build}: a row deleted elsewhere is not added again")
        pg.keyboard.press("Escape")
        # other currencies
        pick(pg,[row(4,"أ","دخل","20",cur="USD"),row(5,"ج","دخل","7",cur="EUR")])
        ok("لم يُقرأ" in pg.inner_text("#ldimp"),f"{build}: a currency it does not know is left out and said"); go(pg)
        ok(bals(pg).get("أ")==94 and bals(pg).get("أ (USD)")==20 and "ج" not in bals(pg),f"{build}: dollars never land in a pound wallet {bals(pg)}")
        # an import can be taken back
        b=bals(pg); n=len(rows(pg)); pick(pg,[row(6,"جديدة","دخل","3")]); go(pg); pg.click(".toast-undo")
        ok(until(pg,f"ldM['{M}'].tx.length==={n}") and until(pg,"ldWallets().every(w=>w.name!=='جديدة')") and bals(pg)==b,f"{build}: undo after an import")
        # part of the file first, then all of it: once
        out,into=row(7,"أ","تحويل","-11"),row(8,"ب","تحويل","11")
        for first,label in ((out,"the out line"),(into,"the in line")):
            b=bals(pg); pick(pg,[first]); go(pg); pick(pg,[out,into])
            if pg.locator("#ld-imp-go").is_enabled(): go(pg)
            else: pg.keyboard.press("Escape")
            a=bals(pg); moved=[r for r in rows(pg) if r["a"]==11]
            ok(len(moved)==1 and a["أ"]==b["أ"]-11 and a["ب"]==b["ب"]+11,f"{build}: {label} first, then both: one transfer {moved}")
            pg.evaluate("([m,id])=>ldPatch(m,[{id,_del:true}]).then(render)",[M,moved[0]["id"]])
        # a deleted wallet can come back
        pg.click('[data-ldtab="wal"]'); pg.click("#ld-wadd"); pg.fill("#ld-wname","فارغة"); pg.click("#ld-wsave"); until(pg,"ldWallets().some(w=>w.name==='فارغة')")
        pg.click('.ld-wal:has-text("فارغة")'); pg.click("#ld-wdel"); pg.click(".toast-undo"); ok(until(pg,"ldWallets().some(w=>w.name==='فارغة')"),f"{build}: a deleted wallet comes back")
        # what has not come is not empty
        pg.evaluate("arrived.config=false;ldTab='tx';render()"); ok(pg.locator("#ld-add").count()==0 and pg.locator("[data-ldimport]").count()==0,f"{build}: no adding before the wallets are here")
        pg.evaluate("arrived.config=false;weekFail('config')"); ok(pg.locator("#mny [data-weekretry]").count()==1,f"{build}: a failed load says so, with a retry")
        pg.evaluate("arrived.config=true;arrived.ledger=false;weekFail('ledger')"); ok(pg.locator("#mny [data-weekretry]").count()==1,f"{build}: for the rows too")
    # offline: the entry reaches the store afterwards
    with page(390,844,build=build) as pg:
        fresh(pg); add(pg,"10"); pg.wait_for_timeout(2500)
        pg.context.set_offline(True); pg.gh.offline=True; add(pg,"20"); pg.wait_for_timeout(500); pg.gh.offline=False; pg.context.set_offline(False)
        sent=False
        for _ in range(60):
            pg.evaluate("dispatchEvent(new Event('online'))"); pg.wait_for_timeout(1000)
            if sorted(r["a"] for d in pg.gh.load_json("ledger").values() for r in d["tx"])==[10,20]: sent=True; break
        ok(sent,f"{build}: what was entered offline is sent {pg.gh.load_json('ledger')}")
# a restore file: a row the page could not draw is not taken
with page(390,844,build=SB_BUILD) as pg:
    fresh(pg); good={"id":"t1","d":T,"k":"exp","a":5}
    for bad in ({**good,"d":None},{**good,"a":""},{k:v for k,v in good.items() if k!="id"},{**good,"k":"x"}):
        ok(pg.evaluate("v=>BT_ROW.ledger(v)",{"tx":[bad]})==False,f"refused {bad}")
    ok(pg.evaluate("v=>BT_ROW.ledger(v)",{"tx":[good]})==True,"a good one is taken")
done()
