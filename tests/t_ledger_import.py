# money ledger: importing the Khazen Ameen CSV (made-up rows): transfers become one row, fees, loans, currencies, and nothing twice
from harness import *
M=testclock.today().isoformat()[:7]; D=M+"-01"
HEAD="#,التاريخ,المرجع,الحساب,العملة/الأصل,سعر الصرف,نوع المعاملة,التصنيف,البيان / الوصف,المستفيد / الدافع,الكمية,الوحدة,رسوم التحويل,المبلغ,الرصيد التراكمي"
def row(n,acc,typ,amt,cat="",desc="",who="",fee="",cur="EGP"): return f'{n},{D},,{acc},{cur},1.0,{typ},{cat},"{desc}",{who},,,{fee},{amt},0'
ROWS=[row(1,"محفظة تجريبية","مصروف","-50.0","طعام","قهوة, و\"\"سكر\"\""),
      row(2,"محفظة تجريبية","مصروف","-50.0","طعام","قهوة, و\"\"سكر\"\""),
      row(3,"بنك تجريبي","دخل","1000.0","دخل العمل","دفعة"),
      row(4,"بنك تجريبي","تحويل","-200.0"), row(5,"محفظة تجريبية","تحويل","200.0"),
      row(6,"بنك تجريبي","مصروف","-100.0",desc="فاتورة",fee="2.0"),
      row(7,"محفظة تجريبية","دين / سلفة","-30.0",who="صديق"),
      row(8,"محفظة تجريبية","دين / سلفة","70.0"),
      row(9,"دولار تجريبي","دخل","20.0",cur="USD"),
      row(10,"بنك تجريبي","تعجيل زكاة","-10.0")]
def csv(rows): return ("﻿خازن أمين - تقرير\nتاريخ الصدير,x\n\n"+HEAD+"\n"+"\n".join(rows)+"\n\n--- ملخص ---\nإجمالي الدخول,1\n").encode("utf-8")
def pick(pg,rows):
    pg.set_input_files("#ld-file",files=[{"name":"t.csv","mimeType":"text/csv","buffer":csv(rows)}]); until(pg,"!document.getElementById('ldimp').hidden")
def go(pg): pg.click("#ld-imp-go"); until(pg,"document.getElementById('ldimp').hidden")
n=lambda pg:pg.evaluate("m=>((ldM[m]||{}).tx||[]).length",M)
bals=lambda pg:pg.evaluate("Object.fromEntries(ldWallets().map(w=>[w.name,ldBalance(w.id)]))")
for build in ("stage_full.html",SB_BUILD):
    with page(390,844,build=build) as pg:
        pg.set_default_timeout(5000); pg.wait_for_timeout(500); pg.evaluate("mnyOn=true;goView('money')")
        pick(pg,ROWS); t=pg.inner_text("#ldimp"); ok("9" in t and "جديدة" in t,f"{build}: the review counts before adding {t!r}")
        ok(n(pg)==0,f"{build}: nothing is added before the button")
        go(pg); ok(until(pg,f"ldM['{M}'].tx.length===9"),f"{build}: two rows of a transfer are one, twins are both kept ({n(pg)})")
        b=bals(pg); ok(b=={"محفظة تجريبية":140,"بنك تجريبي":688,"دولار تجريبي":20},f"{build}: balances as the file says, fee included {b}")
        s=pg.evaluate("m=>ldSum(m)",M); ok(s["inc"]==1000 and s["out"]==212,f"{build}: transfers, loans and dollars are not in the sums {s}")
        ok('قهوة, و"سكر"' in pg.inner_text("#mny"),f"{build}: commas and quotes are read")
        pick(pg,ROWS); ok(pg.locator("#ld-imp-go").is_disabled(),f"{build}: the same file again has nothing new"); pg.keyboard.press("Escape")
        pick(pg,[row(1,"محفظة تجريبية","مصروف","-9.0",desc="جديدة")]+ROWS); go(pg)
        ok(until(pg,f"ldM['{M}'].tx.length===10"),f"{build}: a later export adds only what is new ({n(pg)})")
        # one that was already typed by hand is left out unless chosen
        pg.click("#ld-add"); pg.fill("#ld-amt","75"); pg.select_option("#ld-w",label="محفظة تجريبية"); pg.fill("#ld-d",D); pg.click("#ld-save")
        until(pg,f"ldM['{M}'].tx.length===11")
        dup=[row(11,"محفظة تجريبية","مصروف","-75.0")]
        pick(pg,dup); ok(pg.locator("[data-ldsame]").count()==1 and not pg.locator("[data-ldsame]").is_checked(),f"{build}: it asks about a hand-typed twin")
        ok(pg.locator("#ld-imp-go").is_disabled(),f"{build}: off by default"); pg.check("[data-ldsame]"); go(pg)
        ok(until(pg,f"ldM['{M}'].tx.length===12"),f"{build}: added when chosen")
        pg.set_input_files("#ld-file",files=[{"name":"x.csv","mimeType":"text/csv","buffer":b"a,b\n1,2\n"}]); ok(until(pg,"document.getElementById('toast').innerText.includes('الملف')"),f"{build}: another file says it cannot be read")
done()
