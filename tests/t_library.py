from harness import *
init=open(S+"/fsmock.js").read()
SAMPLES=[S+"/sample."+x for x in ("md","pdf","docx","png")]  # synthetic, written by make_fixtures.py
if not all(os.path.exists(f) for f in SAMPLES):
    import subprocess,sys; subprocess.run([sys.executable,S+"/make_fixtures.py"],check=True,stdout=subprocess.DEVNULL)
with page(1280,900,init=init) as pg:
    pg.tab("journal"); pg.wait_for_timeout(200)
    pg.screenshot(path=S+"/j_empty.png")
    pg.click(".jp-prompts .chip >> nth=0"); pg.wait_for_timeout(100)
    pg.keyboard.type("خلصت فيديو العميل وكان يوم حلو. "*6); pg.wait_for_timeout(1200)
    ok(pg.evaluate("journal[today()]&&journal[today()].text.includes('خلصت فيديو العميل')"),"journal saved")
    h=pg.evaluate("document.querySelector('.mdx-box[data-md=j-text] .cm-content').offsetHeight"); ok(h>=400,"page grows %d"%h)
    pg.screenshot(path=S+"/j_page.png")
    pg.click('.jp-nav >> nth=0'); pg.wait_for_timeout(200)
    ok("ارجع للنهارده" in pg.inner_text("#view"),"went to yesterday"); pg.click('[data-jday]:has-text("ارجع للنهارده")'); pg.wait_for_timeout(200)
    ok(pg.locator(".jday").count()==1,"day list shows the written day")
    # library
    pg.tab("files"); pg.wait_for_timeout(200); pg.screenshot(path=S+"/lib_empty.png")
    pg.set_input_files("#f-up2",SAMPLES); pg.wait_for_timeout(2500)
    ok(pg.locator(".frow2").count()==4,"4 files added: %d"%pg.locator(".frow2").count())
    ok(len([p for p in pg.gh.blobs if p.startswith("files/")])==4,"stored in the data repo files/")
    pg.screenshot(path=S+"/lib_list.png")
    pg.click('.fr-main:has-text("sample") >> nth=0'); pg.wait_for_timeout(600)
    names=pg.evaluate("fOpen&&fOpen.type"); print("opened",names); pg.screenshot(path=S+"/lib_open1.png")
    pg.click("[data-fback]"); pg.wait_for_timeout(200)
    pg.evaluate("Object.defineProperty(navigator,'pdfViewerEnabled',{get:()=>true,configurable:true})")   # the headless browser of the tests has no viewer
    for t in ["md","docx","pdf","img"]:
        fid=pg.evaluate(f"lib.find(x=>x.type==='{t}').id"); pg.click(f'[data-fopen="{fid}"]'); pg.wait_for_timeout(900)
        sel={"md":".rd-md .task-li","docx":".rd-doc h2,.rd-doc h1,.rd-doc p","pdf":".rd-pdf","img":".rd-img img"}[t]
        ok(pg.locator(sel).count()>=1,f"{t} renders"); pg.screenshot(path=S+f"/lib_{t}.png"); pg.click("[data-fback]"); pg.wait_for_timeout(200)
    fid=pg.evaluate("lib.find(x=>x.type==='md').id"); pg.click(f'[data-fopen="{fid}"]'); pg.wait_for_timeout(500)
    pg.click("[data-fedit]"); pg.fill("#fv-text","# جديد\nسطر"); pg.click("[data-fsave]"); pg.wait_for_timeout(800)
    import base64
    path=pg.evaluate(f"lib.find(x=>x.id==='{fid}').path"); 
    key=[k for k in pg.gh.blobs if k.endswith(path.split('/')[-1]) or path.split('/')[1] in k][0]
    ok(base64.b64decode(pg.gh.blobs[key]).decode()=="# جديد\nسطر","edit saved to repo")
    pg.click(f'[data-fdel="{fid}"]'); pg.wait_for_timeout(100); pg.click(f'[data-fdel="{fid}"]'); pg.wait_for_timeout(800)
    ok(pg.locator(".frow2").count()==3,"delete with confirm")
    # obsidian
    pg.click("[data-vpick]"); pg.wait_for_timeout(600); pg.screenshot(path=S+"/lib_vault.png",full_page=True)
    ok(pg.locator(".vrow").count()==2,"vault files listed")
with page(390,844,init=init) as pg:
    pg.tab("journal"); pg.wait_for_timeout(200); pg.screenshot(path=S+"/j_m.png",full_page=True)
    pg.tab("files"); pg.wait_for_timeout(200); pg.screenshot(path=S+"/lib_m.png")
done()
