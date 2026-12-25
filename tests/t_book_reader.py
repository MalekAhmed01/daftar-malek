# 25 Dec (#54): a PDF on the book's page, a reader, and notes tied to a page. The file stays on this device; place and notes sync.
from harness import *
PDF=b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
def pdf(n):
    """A real n-page PDF: page i says «Page i»."""
    objs=["<</Type/Catalog/Pages 2 0 R>>","<</Type/Pages/Kids[%s]/Count %d>>"%(" ".join("%d 0 R"%(4+2*i) for i in range(n)),n),"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    for i in range(n):
        s="BT /F1 40 Tf 60 700 Td (Page %d) Tj ET"%(i+1)
        objs+=["<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1 3 0 R>>>>/Contents %d 0 R>>"%(5+2*i),"<</Length %d>>stream\n%s\nendstream"%(len(s),s)]
    out=b"%PDF-1.4\n"; at=[]
    for k,o in enumerate(objs): at.append(len(out)); out+=("%d 0 obj%s endobj\n"%(k+1,o)).encode()
    x=len(out); out+=("xref\n0 %d\n0000000000 65535 f \n"%(len(objs)+1)+"".join("%010d 00000 n \n"%a for a in at)+"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF"%(len(objs)+1,x)).encode()
    return out
BOOK=pdf(30)
shown=lambda pg,n:until(pg,f"(document.querySelector('#br-view')||{{dataset:{{}}}}).dataset.page==='{n}'",10000)
def book(pg):
    pg.evaluate("write('tbook',{title:'كتاب التجربة',area:'study',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,book:{total:200,page:10,author:'',log:[]}},true)")
    pg.wait_for_timeout(300); pg.tab("project:tbook"); pg.wait_for_timeout(400)
saved=lambda pg:pg.gh.load_json("tasks")["tbook"]["book"]
up=lambda pg,name,data:(pg.set_input_files("[data-bkfile]",{"name":name,"mimeType":"application/pdf","buffer":data}),pg.wait_for_timeout(700))
with page(1280,850) as pg:
    book(pg)
    ok("على هذا الجهاز" in pg.inner_text("#view"),"says the file stays on this device")
    pg.focus("[data-bkfile]"); ok(pg.evaluate("document.activeElement.matches('[data-bkfile]')"),"the upload can be reached by keyboard")
    up(pg,"x.pdf",b"<html>not a pdf")
    ok(pg.locator("[data-bkread]").count()==0,"a file that is not a PDF is refused")
    up(pg,'كتابي "1".pdf',BOOK)
    ok(pg.locator("[data-bkread]").count()==1 and 'كتابي "1".pdf' in pg.inner_text(".bk-file"),"the file is on the book page")
    pg.reload(); pg.wait_for_timeout(1200); pg.tab("project:tbook"); pg.wait_for_timeout(500)
    ok(pg.locator("[data-bkread]").count()==1,"and still there after a reload")
    pg.click("[data-bkread]"); pg.wait_for_timeout(400)
    ok(pg.locator("#bkread").is_visible() and shown(pg,10) and pg.locator("#br-view canvas").count()==1,"the reader draws my page itself")
    ok(pg.evaluate("(()=>{const c=document.querySelector('#br-view canvas'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=0;i<d.length;i+=4)if(d[i]<100&&d[i+3]>0)return true;return false})()"),"and there is text on it")
    ok(pg.locator("#bkread a[data-bkout]").get_attribute("href").startswith("blob:"),"a way to open it outside, for phones")
    pg.fill("#br-note","فكرة <b>مهمة</b>"); pg.fill("#br-page","25"); pg.click("[data-bknote]"); pg.wait_for_timeout(900)
    n=saved(pg).get("notes",[]); ok(len(n)==1 and n[0]["p"]==25 and n[0]["text"]=="فكرة <b>مهمة</b>","a note tied to page 25")
    ok(pg.input_value("#br-note")=="","the box is ready for the next")
    pg.click("[data-bkplace]"); pg.wait_for_timeout(900)
    b=saved(pg); ok(b["page"]==25 and b["log"][-1]["from"]==10 and b["log"][-1]["to"]==25,"saving my place feeds the reading log")
    pg.fill("#br-note","لم أحفظها"); pg.keyboard.press("Escape"); pg.wait_for_timeout(900)
    ok(pg.locator("#bkread").is_hidden() and len(saved(pg)["notes"])==2,"closing keeps a note still in the box")
    ok(pg.locator(".bk-note").count()==2 and pg.locator(".bk-note b b").count()==0 and "<b>مهمة</b>" in pg.inner_text("#view"),"notes listed on the page, as text")
    pg.click("[data-bkgo='25']>>nth=0"); ok(shown(pg,25),"a note opens its page")
    pg.click("[data-bkclose]"); pg.wait_for_timeout(300)
    with pg.expect_download() as d: pg.click("[data-bkexport]")
    md=open(d.value.path(),encoding="utf8").read(); ok("كتاب التجربة" in md and "ص 25" in md and "لم أحفظها" in md,"export as .md")
    pg.locator("[data-bknotedel]").first.click(); pg.locator("[data-bknotedel]").first.click(); pg.wait_for_timeout(900)
    ok(len(saved(pg)["notes"])==1,"delete a note, on the second press")
    pg.click("[data-bkfiledel]"); pg.click("[data-bkfiledel]"); pg.wait_for_timeout(700)
    ok(pg.locator("[data-bkread]").count()==0 and len(saved(pg)["notes"])==1,"removing the file keeps the notes")
with page(1280,850) as pg:
    book(pg); up(pg,"a.pdf",BOOK); pg.click("[data-bkread]"); shown(pg,10)
    pg.click("[data-bkturn='1']"); ok(shown(pg,11),"next page")
    pg.focus("[data-bkclose]"); pg.keyboard.press("ArrowRight"); ok(shown(pg,12),"arrows turn: an English book goes right")
    pg.click("[data-bkclose]"); pg.wait_for_timeout(900); ok(saved(pg)["page"]==12,"my place is kept by itself")
    pg.click("[data-bkread]"); shown(pg,12); pg.click("[data-bkturn='-1']"); shown(pg,11)
    pg.click("[data-bkclose]"); pg.wait_for_timeout(900); ok(saved(pg)["page"]==12,"looking back does not move my place")
with page(400,850) as pg:
    book(pg); up(pg,"a.pdf",BOOK); pg.click("[data-bkread]"); shown(pg,10)
    pg.evaluate("""()=>{const v=document.querySelector('#br-view canvas'),P=(t,x)=>v.dispatchEvent(new PointerEvent(t,{pointerType:'touch',clientX:x,clientY:300,bubbles:true}));P('pointerdown',300);P('pointerup',100)}""")
    ok(shown(pg,11),"a swipe turns the page")
    pg.screenshot(path=S+"/bk_phone.png")
    box=pg.locator("#bkread .br").bounding_box(); ok(box["width"]>=398 and box["height"]>=840,"phone: full screen")
    ok(pg.evaluate("document.documentElement.scrollWidth<=400"),"phone: nothing wider than the screen")
done()
