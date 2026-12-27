# 15 Dec (#99): on 320–400px phones project names were cut to 1–6 letters, the open file's name to a letter, and the money
# year table's headers ran together. Below 600px the name gets its own line (up to two lines), and table cells keep spacing.
from harness import *
init=open(S+"/fsmock.js").read()
LONG="مشروع تجريبي باسم طويل جداً عشان نشوف هيلف على سطرين ولا لأ في الموبايل الصغير"
for w in (320,400):
    with page(w,800,init=init) as pg:
        pg.evaluate("write('pjlong',{title:'%s',long:true,kind:'',area:'work',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null},true)"%LONG)
        pg.tab("proj"); until(pg,"document.querySelectorAll('.pj-bh').length>1")
        r=pg.evaluate("[...document.querySelectorAll('.pj-bh')].map(b=>{const t=b.querySelector('.pj-t');const lh=parseFloat(getComputedStyle(t).lineHeight)||20;return [t.textContent.trim().slice(0,12),t.scrollWidth<=t.clientWidth+1,Math.round(100*t.clientWidth/b.clientWidth),Math.round(t.clientHeight/lh)]})")
        short=[x for x in r if not x[0].startswith("مشروع تجريبي")]; lng=[x for x in r if x[0].startswith("مشروع تجريبي")]
        ok(short and all(x[1] for x in short),f"{w}px: short project names are shown whole: {short}")
        ok(r and all(x[2]>=60 for x in r),f"{w}px: a project name gets most of the row width")
        ok(lng and lng[0][3]==2,f"{w}px: a long project name takes two lines: {lng}")
        pg.evaluate("ldTab='sheets'"); pg.tab("money"); until(pg,"document.querySelectorAll('.mny-t th').length>0")
        th=pg.evaluate("[...document.querySelectorAll('.mny-t th')].map(e=>parseFloat(getComputedStyle(e).paddingInlineStart))")
        ok(th and all(x>=6 for x in th),f"{w}px: money table headers keep space between them")
        pg.tab("files")
        pg.set_input_files("#f-up2",[{"name":"تقرير المشروع النهائي للعميل نسخة تالتة بعد التعديلات.md","mimeType":"text/markdown","buffer":"# x\n".encode()}])
        until(pg,"document.querySelectorAll('.frow2').length>0")
        pg.click('.fr-main >> nth=0'); pg.wait_for_selector(".rd-t b")
        fb=pg.evaluate("(b=>{const lh=parseFloat(getComputedStyle(b).lineHeight)||20;return [b.clientWidth,Math.round(b.clientHeight/lh)]})(document.querySelector('.rd-t b'))")
        ok(fb[0]>=0.6*w and fb[1]>=2,f"{w}px: the open file's long name gets its own line and wraps: {fb}")
        # read in one step: the page can repaint between finding the button and measuring it, and bounding_box() is then None
        b=pg.evaluate("(()=>{const r=document.querySelector('[data-fback]').getBoundingClientRect();return {x:r.x,width:r.width}})()"); ok(b["width"]>0 and b["x"]>=0 and b["x"]+b["width"]<=w,f"{w}px: «‹ الملفات» stays on screen")
done()
