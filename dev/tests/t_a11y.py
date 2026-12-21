from harness import *
import sys
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
with page(1280,820,build=B) as pg:
    pg.tab("today")
    ok(pg.locator("a.skip-link").count()==1,"skip link exists")
    pg.reload(); pg.wait_for_timeout(900)
    pg.keyboard.press("Tab"); ok(pg.evaluate("document.activeElement.className")=="skip-link","first Tab lands on the skip link")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
    ok(pg.evaluate("document.activeElement.id")=="view","skip link moves focus to the main content")
    ok(pg.evaluate("!!document.getElementById('dk-grip')&&document.getElementById('dk-grip').hasAttribute('aria-valuenow')") or not pg.evaluate("!!document.getElementById('dk-grip')"),"resizer has a value")
    ok(pg.evaluate("document.querySelectorAll('h4').length")==0,"no skipped heading levels (no h4 on today)")
    pg.tab("clients"); ok(pg.evaluate("document.querySelectorAll('.proj-head h3').length")==0,"clients: headings are h2 under the page h1")
    ok(pg.evaluate("document.documentElement.lang")=="ar" and pg.evaluate("document.documentElement.dir")=="rtl","lang and dir set")
    pg.tab("focus"); ok(pg.evaluate("[...document.querySelectorAll('.tb')].every(e=>e.getAttribute('role')==='img')"),"chart bars have a role")
with page(390,844,build=B) as pg:
    pg.tab("today"); pg.evaluate("openEditor(tasks.find(t=>t.id==='d1018-3'))"); pg.wait_for_timeout(300)
    ok(pg.evaluate("document.querySelector('#editor').getAttribute('role')")=="dialog","task window is a dialog")
    out=0
    for i in range(30):
        pg.keyboard.press("Tab"); out+=0 if pg.evaluate("!!document.activeElement.closest('#overlay')") else 1
    ok(out==0,"Tab stays inside the task window on a phone")

with page(390,800,scheme="light",build=B) as pg:
    pg.tab("settings"); pg.wait_for_timeout(400)
    off=pg.evaluate("[...document.querySelectorAll('.set-nav button')].filter(e=>{const b=e.getBoundingClientRect();return b.left<-1||b.right>innerWidth+1}).length")
    ok(pg.locator(".set-nav button").count()>=8,"the settings index is there")
    ok(off==0,"settings section chips all visible on a phone, off-screen: %s"%off)
done()
