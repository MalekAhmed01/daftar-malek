# 25 Dec (#54): a PDF on the book's page, a reader, and notes tied to a page. The file stays on this device; place and notes sync.
from harness import *
PDF=b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
def pdf(n,toc=False):
    """A real n-page PDF: page i says «Page i». toc: a table of contents with one entry, pointing at page 3."""
    objs=["<</Type/Catalog/Pages 2 0 R>>","<</Type/Pages/Kids[%s]/Count %d>>"%(" ".join("%d 0 R"%(4+2*i) for i in range(n)),n),"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    for i in range(n):
        s="BT /F1 40 Tf 60 700 Td (Page %d) Tj ET"%(i+1)
        objs+=["<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1 3 0 R>>>>/Contents %d 0 R>>"%(5+2*i),"<</Length %d>>stream\n%s\nendstream"%(len(s),s)]
    if toc:
        root=len(objs)+1; objs[0]="<</Type/Catalog/Pages 2 0 R/Outlines %d 0 R>>"%root
        objs+=["<</Type/Outlines/First %d 0 R/Last %d 0 R/Count 1>>"%(root+1,root+1),"<</Title(Chapter <b>two</b>)/Parent %d 0 R/Dest[%d 0 R/Fit]>>"%(root,4+2*2)]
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
def at_page(pg,n):
    """my page reached the store (a fixed wait is too short when several tests run)"""
    for _ in range(50):
        if saved(pg)["page"]==n: return True
        pg.wait_for_timeout(100)
    return False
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
    pg.click("[data-bkclose]"); ok(at_page(pg,12),"my place is kept by itself")
    pg.click("[data-bkread]"); shown(pg,12); pg.click("[data-bkturn='-1']"); shown(pg,11)
    pg.click("[data-bkclose]"); pg.wait_for_timeout(900); ok(saved(pg)["page"]==12,"looking back does not move my place")
with page(400,850) as pg:
    book(pg); up(pg,"a.pdf",BOOK); pg.click("[data-bkread]"); shown(pg,10)
    pg.evaluate("""()=>{const v=document.querySelector('#br-view canvas'),P=(t,x)=>v.dispatchEvent(new PointerEvent(t,{pointerType:'touch',clientX:x,clientY:300,bubbles:true}));P('pointerdown',300);P('pointerup',100)}""")
    ok(shown(pg,11),"a swipe turns the page")
    pg.screenshot(path=S+"/bk_phone.png")
    box=pg.locator("#bkread .br").bounding_box(); ok(box["width"]>=398 and box["height"]>=840,"phone: full screen")
    ok(pg.evaluate("document.documentElement.scrollWidth<=400"),"phone: nothing wider than the screen")
# 25 Dec, Malek: a library with covers and a reader worth reading in
with page(1280,850) as pg:
    book(pg); up(pg,"a.pdf",pdf(30,toc=True))
    ok(until(pg,"!!document.querySelector('.bk-hero img.bk-cover')",10000),"the cover is the book's first page")
    ok("متابعة القراءة" in pg.inner_text(".bk-hero"),"the book page offers to go on reading")
    pg.tab("proj"); pg.wait_for_timeout(500)
    ok(pg.locator(".bk-shelf [data-bkopen='tbook'] img").count()==1,"the shelf shows it with its cover")
    pg.click(".bk-shelf [data-bkopen='tbook']"); pg.wait_for_timeout(300); ok(pg.evaluate("projId")=="tbook","and opens its page")
    pg.click("[data-bkread]"); shown(pg,10)
    h=pg.evaluate("[document.querySelector('#br-view canvas').offsetHeight,document.querySelector('#br-view').clientHeight]"); ok(h[0]<=h[1],"wide screen: the whole page is in view "+str(h))
    w=lambda:pg.evaluate("document.querySelector('#br-view canvas').offsetWidth")
    a=w(); pg.click("[data-bkzoom='1']"); ok(until(pg,f"document.querySelector('#br-view canvas').offsetWidth>{a}",5000),"zoom in")
    pg.click("[data-bkzoom='-1']"); pg.wait_for_timeout(600)
    pg.click("[data-bktheme='night']"); ok(pg.get_attribute("#bkread .br","data-theme")=="night","night reading")
    pg.eval_on_selector("#br-range","e=>{e.value=20;e.dispatchEvent(new Event('change',{bubbles:true}))}"); ok(shown(pg,20),"the slider jumps")
    ok("20" in pg.inner_text(".br-count") and "30" in pg.inner_text(".br-count"),"where I am, out of how many")
    pg.click("[data-bktab='toc']"); ok(pg.locator(".br-toc button").count()==1 and "<b>two</b>" in pg.inner_text(".br-toc"),"table of contents, as text")
    pg.click(".br-toc button"); ok(shown(pg,3),"an entry opens its page")
    pg.click("[data-bktab='notes']"); pg.fill("#br-note","على الصفحة الثالثة"); pg.click("[data-bknote]"); pg.wait_for_timeout(900)
    ok("على الصفحة الثالثة" in pg.inner_text(".br-side"),"the note shows beside the page")
    pg.click("[data-bkclose]"); pg.wait_for_timeout(900); pg.click("[data-bkread]"); pg.wait_for_timeout(600)
    ok(pg.get_attribute("#bkread .br","data-theme")=="night","the reading look is remembered")
    lum="""s=>{const v=c=>{c=c.match(/[\\d.]+/g).slice(0,3).map(x=>x/255).map(x=>x<=.03928?x/12.92:((x+.055)/1.055)**2.4);return .2126*c[0]+.7152*c[1]+.0722*c[2]};
      const bg=v(getComputedStyle(document.querySelector('#bkread .br')).backgroundColor);return [...document.querySelectorAll('#bkread .br-b,#bkread .br-n,#bkread .br-count')].filter(e=>e.getClientRects().length).map(e=>{const a=v(getComputedStyle(e).color);return [(Math.max(a,bg)+.05)/(Math.min(a,bg)+.05),e.textContent]}).filter(x=>x[0]<4.5)}"""
    ok(pg.evaluate(lum)==[],"night: every button can be read "+str(pg.evaluate(lum)))
    pg.fill("#br-page","150"); pg.keyboard.press("Enter"); ok(shown(pg,30) and pg.input_value("#br-page")=="30","past the end of the file stops at its last page")
with page(400,850) as pg:
    book(pg); up(pg,"a.pdf",BOOK); pg.click("[data-bkread]"); shown(pg,10)
    ok(not pg.locator(".br-side").is_visible(),"phone: the page has the screen")
    pg.click("[data-bkpanel]"); ok(pg.locator("#br-note").is_visible(),"phone: notes open over it")
    pg.click("[data-bkpanel]"); ok(not pg.locator(".br-side").is_visible(),"and close again")
    ok(pg.evaluate("document.documentElement.scrollWidth<=400"),"phone: nothing wider")
done()
