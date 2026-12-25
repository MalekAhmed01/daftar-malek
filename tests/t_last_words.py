# #14: what was typed a moment before the page goes away (closed, or the phone switches app) is kept: the journal, and a note being written.
from harness import *
HIDE="()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}"
for how in ("hidden","pagehide"):
    with page(400,850) as pg:
        pg.tab("journal"); pg.wait_for_selector("#j-text"); pg.gh.offline=True   # nothing can leave: only what is kept on the device counts
        pg.fill("#j-text","آخر سطر كتبته قبل ما أقفل")
        pg.evaluate(HIDE if how=="hidden" else "()=>{dispatchEvent(new Event('pagehide'))}")
        kept=pg.evaluate("Object.keys(localStorage).some(k=>(localStorage.getItem(k)||'').includes('آخر سطر كتبته'))"); ok(kept,f"{how}: the last words are on the device at once")
        pg.gh.offline=False
with page(400,850) as pg:
    pg.tab("notes"); pg.click("[data-kcopen=text]"); pg.fill("#n-text","فكرة لسه بكتبها"); pg.gh.offline=True
    pg.evaluate(HIDE); ok(pg.evaluate("Object.keys(localStorage).some(k=>(localStorage.getItem(k)||'').includes('فكرة لسه بكتبها'))"),"a new note still in its box is kept too")
    ok(pg.input_value("#n-text")=="فكرة لسه بكتبها","and the box stays open for the rest"); pg.gh.offline=False
    pg.reload(); pg.wait_for_timeout(1000); pg.tab("notes"); pg.wait_for_timeout(300)
    ok(pg.locator("#n-text").count()==1 and pg.input_value("#n-text")=="فكرة لسه بكتبها","after the page was dropped, the box comes back as it was")
    pg.click("[data-kcclose]"); pg.wait_for_timeout(1500); ok(sum(1 for v in pg.gh.load_json("notes").values() if v.get("text")=="فكرة لسه بكتبها")==1,"closing it saves one note")
    pg.reload(); pg.wait_for_timeout(1000); pg.tab("notes"); ok(pg.locator("#n-text").count()==0,"and the kept draft is gone")
with page(400,850) as pg:
    pg.tab("notes"); pg.click("[data-kcopen=text]"); pg.fill("#n-text","سر"); pg.evaluate(HIDE)
    pg.evaluate("()=>{kc.open=false;const k=Object.keys(localStorage).find(k=>k.includes('note-draft')),d=JSON.parse(localStorage.getItem(k));d.of='someone-else';localStorage.setItem(k,JSON.stringify(d))}")
    pg.reload(); pg.wait_for_timeout(1000); pg.tab("notes"); ok(pg.locator("#n-text").count()==0 and not pg.evaluate("Object.values(localStorage).some(v=>v.includes('سر'))"),"another notebook in this browser does not see it, and it is removed")
    pg.click("[data-kcopen=text]"); pg.fill("#n-text","سر"); pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.evaluate(HIDE); pg.evaluate("()=>{jForget()}"); pg.reload(); pg.wait_for_timeout(800); ok(not pg.evaluate("Object.values(localStorage).some(v=>v.includes('سر'))"),"signing out removes it")
with page(400,850) as pg:
    keep="Object.values(localStorage).some(v=>v.includes('%s'))"
    pg.tab("notes"); pg.click("[data-kcopen=list]"); pg.fill('[data-klnew="kc"]',"لبن ونسيت أدوس إنتر"); pg.evaluate(HIDE); ok(pg.evaluate(keep%"لبن ونسيت"),"an item still being typed in a list is kept")
    pg.reload(); pg.wait_for_timeout(1000); pg.tab("notes"); ok(until(pg,"[...document.querySelectorAll('#kc [data-kli]')].some(i=>i.value.includes('لبن ونسيت'))"),"and comes back as an item")
    pg.evaluate("void(db.gone=()=>true)"); pg.evaluate(HIDE); ok(not pg.evaluate(keep%"لبن ونسيت"),"signed out in another tab: this one writes nothing and removes the draft")
with page(400,850) as pg:
    pg.tab("journal"); pg.wait_for_selector("#j-text"); pg.fill("#j-text","سطر قبل القفل"); pg.evaluate("()=>{dispatchEvent(new Event('pagehide'))}"); pg.reload(); pg.wait_for_timeout(1000); pg.tab("journal")
    ok(until(pg,"(document.querySelector('#j-text')||{}).value&&document.querySelector('#j-text').value.includes('سطر قبل القفل')"),"the journal shows it after opening again")
with page(400,850,build=SB_BUILD) as pg:
    pg.tab("notes"); pg.click("[data-kcopen=text]"); pg.fill("#n-text","مسودة في حساب"); pg.evaluate(HIDE); pg.reload(); pg.wait_for_timeout(1200); pg.tab("notes")
    ok(until(pg,"(document.querySelector('#n-text')||{}).value==='مسودة في حساب'"),"the same in an account")
    pg.evaluate("sbSess=null"); pg.evaluate(HIDE); ok(not pg.evaluate("Object.values(localStorage).some(v=>v.includes('مسودة في حساب'))"),"and nothing stays after signing out")
done()
