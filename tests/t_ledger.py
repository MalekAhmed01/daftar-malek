# money ledger, stage 1: quick add, the day list, wallets with an opening balance, a transfer with a fee, the last used wallet; in both stores
from harness import *
T=testclock.today().isoformat(); M=T[:7]
OPEN="()=>{mnyOn=true;goView('money')}"
bal=lambda pg,w:pg.evaluate("w=>ldBalance(w)",w)
rows=lambda pg:pg.evaluate("m=>((ldM[m]||{}).tx||[])",M)
def add(pg,kind,amt,**f):
    pg.click("#ld-add"); pg.click(f'[data-ldk="{kind}"]'); pg.fill("#ld-amt",amt)
    for k,v in f.items():
        if k=="cat": pg.click(f'[data-ldcat="{v}"]')
        elif k in ("w","to"): pg.select_option("#ld-"+k,v)
        else: pg.fill("#ld-"+k,v)
    pg.click("#ld-save"); until(pg,"document.getElementById('ldov').hidden")
for build in ("stage_full.html",SB_BUILD):
    with page(390,844,build=build) as pg:
        pg.set_default_timeout(5000); pg.wait_for_timeout(500); pg.evaluate(OPEN)
        ok(pg.locator("#ld-add").is_visible(),f"{build}: the ledger is the first tab of money")
        ok("أول معاملة" in pg.inner_text("#mny"),f"{build}: nothing yet, and it says the first step")
        pg.click("#ld-add"); ok(pg.evaluate("document.activeElement.id")=="ld-amt",f"{build}: the form opens on the amount")
        pg.click("#ld-save"); ok(not pg.evaluate("document.getElementById('ldov').hidden") and rows(pg)==[],f"{build}: no amount, nothing saved")
        pg.keyboard.press("Escape"); ok(pg.evaluate("document.getElementById('ldov').hidden"),f"{build}: Escape closes")
        add(pg,"exp","١٨٠",cat="طعام",note="غداء <b>")
        r=rows(pg); ok(len(r)==1 and r[0]["a"]==180 and r[0]["cat"]=="طعام" and r[0]["w"]=="cash" and r[0]["d"]==T,f"{build}: an expense with Arabic digits, today, the first wallet {r}")
        ok(pg.evaluate("ldWallets().map(w=>w.id)")==["cash"],f"{build}: the first wallet is kept")
        t=pg.inner_text(".ld-day"); ok("طعام" in t and "غداء <b>" in t and "180" in t,f"{build}: the day lists it, a note stays text {t!r}")
        # wallets
        pg.click('[data-ldtab="wal"]'); pg.click("#ld-wadd"); pg.fill("#ld-wname","البنك"); pg.fill("#ld-wopen","1000"); pg.click("#ld-wsave")
        ok(until(pg,"ldWallets().length===2"),f"{build}: a second wallet"); bank=pg.evaluate("ldWallets()[1].id")
        ok(bal(pg,bank)==1000 and bal(pg,"cash")==-180,f"{build}: the opening balance counts")
        pg.click('[data-ldtab="tx"]')
        add(pg,"move","300",w=bank,to="cash",fee="5")
        ok(bal(pg,bank)==695 and bal(pg,"cash")==120,f"{build}: a transfer moves the money and the fee leaves the sender {bal(pg,bank)} {bal(pg,'cash')}")
        s=pg.evaluate("m=>ldSum(m)",M); ok(s["inc"]==0 and s["out"]==185,f"{build}: a transfer is not income or spending, its fee is spending {s}")
        add(pg,"inc","4000",w=bank); add(pg,"lend","300")
        s=pg.evaluate("m=>ldSum(m)",M); ok(s["inc"]==4000 and s["out"]==185,f"{build}: a loan is not spending {s}")
        pg.click("#ld-add"); ok(pg.input_value("#ld-w")==bank,f"{build}: a new entry starts with the last used wallet"); pg.keyboard.press("Escape")
        # edit, delete, undo
        x=[r for r in rows(pg) if r["k"]=="exp"][0]
        pg.click(f'[data-ldrow="{M}|{x["id"]}"]'); pg.fill("#ld-amt","200"); pg.click("#ld-save")
        ok(until(pg,f"ldM['{M}'].tx.find(r=>r.id==='{x['id']}').a===200"),f"{build}: a row is edited"); ok(len(rows(pg))==4,f"{build}: not added again")
        pg.click(f'[data-ldrow="{M}|{x["id"]}"]'); pg.click("#ld-del"); ok(until(pg,f"ldM['{M}'].tx.length===3"),f"{build}: deleted")
        pg.click(".toast-undo"); ok(until(pg,f"ldM['{M}'].tx.length===4"),f"{build}: and back")
        # a date in another month moves the row there
        prev=pg.evaluate("m=>mnyShift(m,-1)",M)
        pg.click(f'[data-ldrow="{M}|{x["id"]}"]'); pg.fill("#ld-d",prev+"-15"); pg.click("#ld-save")
        ok(until(pg,f"(ldM['{prev}']||{{tx:[]}}).tx.length===1&&ldM['{M}'].tx.length===3"),f"{build}: moved to its month, once")
        pg.wait_for_timeout(1500); pg.reload(); pg.wait_for_timeout(1500); pg.evaluate(OPEN)
        ok(until(pg,f"(ldM['{M}']||{{tx:[]}}).tx.length===3&&ldWallets().length===2"),f"{build}: kept after a reload")
        ok(pg.evaluate("document.documentElement.scrollWidth<=391"),f"{build}: nothing wider than the phone")
        hs=pg.evaluate("[...document.querySelectorAll('.ld-row,#ld-add,[data-ldtab]')].map(e=>e.getBoundingClientRect().height)"); ok(hs and min(hs)>=44,f"{build}: easy to press {hs}")
        pg.click('[data-ldtab="sheets"]'); ok("ملخص السنة" in pg.inner_text("#mny"),f"{build}: the work and expense sheets are still there")
# offline: what is entered stays and is sent when the network is back
with page(390,844) as pg:
    pg.set_default_timeout(5000); pg.wait_for_timeout(500); pg.evaluate(OPEN); add(pg,"exp","10"); pg.wait_for_timeout(1500)
    pg.context.set_offline(True); add(pg,"exp","20")
    ok(len(rows(pg))==2,"offline: the entry is listed"); pg.context.set_offline(False)
done()
