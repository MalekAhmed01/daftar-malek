# 25 Dec, review of the library and reader (#54): big files, slow loading, replaced files, touch, and a reader that cannot load pdf.js.
exec(open("t_book_reader.py",encoding="utf8").read().split("with page(1280,850)")[0])
WIDE=BOOK.replace(b"[0 0 595 842]",b"[0 0 842 595]")
# the first load of pdf.js takes `ms`, the following ones none
SLOW="ms=>{const o=bkLoad;let n=0;bkLoad=()=>n++?o():new Promise(r=>setTimeout(()=>r(o()),ms))}"
canvas="document.querySelector('#br-view canvas')"
swipe="""()=>{const v=document.querySelector('#br-view canvas'),P=(t,x)=>v.dispatchEvent(new PointerEvent(t,{pointerType:'touch',clientX:x,clientY:300,bubbles:true}));P('pointerdown',300);P('pointerup',100)}"""
with page(1280,850) as pg:
    book(pg); pg.evaluate(SLOW,1500)
    up(pg,"a.pdf",BOOK); pg.click("[data-bkfiledel]"); pg.click("[data-bkfiledel]"); pg.wait_for_selector("[data-bkfile]",state="attached"); up(pg,"b.pdf",WIDE)
    pg.fill("[data-bkauthor]","كاتب لم يُحفظ بعد")
    ok(until(pg,"!!document.querySelector('.bk-hero img.bk-cover')",10000),"a cover comes")
    pg.wait_for_timeout(2500)
    ok(pg.evaluate("(()=>{const i=document.querySelector('.bk-hero img.bk-cover');return i.naturalWidth>i.naturalHeight})()"),"the cover is the new file's, not the one it replaced")
    ok(pg.input_value("[data-bkauthor]")=="كاتب لم يُحفظ بعد","drawing a cover does not wipe what is being typed")
with page(1280,850) as pg:
    book(pg); up(pg,"a.pdf",BOOK); until(pg,"!!document.querySelector('.bk-hero img.bk-cover')",10000)
    pg.evaluate(SLOW,1200); pg.click("[data-bkread]"); pg.wait_for_selector("#br-view")
    pg.click("[data-bkzoom='1']"); pg.click("[data-bkpanel]"); pg.click("[data-bkpanel]")
    ok(pg.locator("#br-view iframe").count()==0 and "جارٍ" in pg.inner_text("#br-view"),"pressing while the book loads: it says it is loading")
    ok(shown(pg,10) and not pg.evaluate("document.querySelector('#bkread').classList.contains('br-plain')"),"and the reader still opens")
    pg.eval_on_selector("#br-range","e=>{e.value=22;e.dispatchEvent(new Event('input',{bubbles:true}))}"); ok("22" in pg.inner_text(".br-count"),"the count follows the slider while it is dragged")
with page(2000,2600,init="Object.defineProperty(window,'devicePixelRatio',{get:()=>2})") as pg:
    book(pg); up(pg,"a.pdf",BOOK); pg.click("[data-bkread]"); shown(pg,10); a=pg.evaluate(canvas+".offsetWidth")
    for _ in range(8): pg.click("[data-bkzoom='1']")
    ok(until(pg,f"{canvas}.offsetWidth>={a}*2.9",10000),"three times the size")
    px=pg.evaluate(f"{canvas}.width*{canvas}.height"); ok(px<=16.1e6,"and never more pixels than Safari can draw: %d"%px)
with page(400,850,scheme="dark") as pg:
    book(pg); up(pg,"a.pdf",BOOK); pg.click("[data-bkread]"); shown(pg,10)
    pg.click("[data-bkpanel]"); r=pg.evaluate("""()=>{const v=c=>{c=c.match(/[\\d.]+/g).slice(0,3).map(x=>x/255).map(x=>x<=.03928?x/12.92:((x+.055)/1.055)**2.4);return .2126*c[0]+.7152*c[1]+.0722*c[2]};
      const a=v(getComputedStyle(document.querySelector('.br-side .note')).color),b=v(getComputedStyle(document.querySelector('.br-side')).backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}"""); ok(r>=4.5,"dark notebook, paper reader: the panel can be read %.1f"%r)
    pg.click("[data-bkpanel]"); pg.click("[data-bkzoom='1']"); pg.wait_for_timeout(500); pg.evaluate(swipe); pg.wait_for_timeout(500)
    ok(pg.evaluate("document.querySelector('#br-view').dataset.page")=="10","zoomed in, a swipe moves around the page and does not turn it")
    pg.set_viewport_size({"width":850,"height":390}); pg.click("[data-bkpanel]"); pg.wait_for_timeout(300)
    b=pg.locator("[data-bknote]").bounding_box(); ok(b and b["y"]+b["height"]<=390,"phone on its side: the save button is on the screen "+str(b))
with page(400,850) as pg:
    book(pg); pg.evaluate("()=>{bkLoad=()=>Promise.reject(new Error('blocked'))}"); up(pg,"a.pdf",BOOK); pg.click("[data-bkread]")
    ok(until(pg,"document.querySelector('#bkread').classList.contains('br-plain')"),"no pdf.js: the browser's own viewer")
    ok(pg.locator("[data-bkout]").is_visible(),"phone: and a way to open the file outside")
done()
