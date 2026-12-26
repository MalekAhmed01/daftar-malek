from harness import *
# the timer in a window of its own, over other programs (documentPictureInPicture). The browser's window is faked with a frame,
# so what is in it can be read and pressed; closing it says "pagehide", as the real one does
FAKE="""const fake={opened:0,requestWindow:async o=>{fake.opened++;
  const f=document.createElement('iframe');f.id='fakepip';f.style.cssText='position:fixed;top:0;left:0;width:'+o.width+'px;height:'+o.height+'px;z-index:99999;border:0';
  document.body.appendChild(f);const w=f.contentWindow;w.close=()=>{w.dispatchEvent(new w.Event('pagehide'));f.remove()};return w}};
  Object.defineProperty(window,'documentPictureInPicture',{value:fake,configurable:true})"""
NONE="Object.defineProperty(window,'documentPictureInPicture',{value:undefined})"
with page(w=1280,init=FAKE) as pg:
    win=pg.frame_locator("#fakepip")
    text=lambda:" | ".join(win.locator("body").inner_text().split("\n"))
    opened=lambda:pg.evaluate("documentPictureInPicture.opened")
    there=lambda:pg.locator("#fakepip").count()==1
    pg.locator('[data-pomo]').first.dispatch_event('click'); pg.wait_for_timeout(300)
    ok(not there(),"nothing opens by itself before it was asked for")
    pg.click("#pomo [data-float]"); pg.wait_for_timeout(300)
    name=pg.evaluate("pomo.title")
    ok(there() and name in text(),"the button on the bar opens the window, with the task's name")
    a=win.locator("#fl-t").inner_text(); pg.wait_for_timeout(1300); b=win.locator("#fl-t").inner_text()
    ok(":" in a and a!=b,f"the time runs in the window ({a} then {b})")
    ok(win.locator("html").get_attribute("dir")=="rtl","the window reads right to left")
    win.locator("[data-fl=pause]").click(); pg.wait_for_timeout(200)
    ok(pg.evaluate("!!pomo.pausedAt") and win.locator("[data-fl=resume]").count()==1,"pause from the window")
    win.locator("[data-fl=resume]").click(); pg.wait_for_timeout(200); ok(pg.evaluate("!pomo.pausedAt"),"resume from the window")
    n=pg.evaluate("pomo.len"); win.locator("[data-fl=plus]").click(); pg.wait_for_timeout(200)
    ok(pg.evaluate("pomo.len")==n+300000,"five more minutes from the window")
    pg.click("#pomo [data-pomo-pause]"); pg.wait_for_timeout(200); ok(win.locator("[data-fl=resume]").count()==1,"the window follows the page")
    pg.click("#pomo [data-pomo-resume]")
    pg.tab("notes"); ok(there() and name in text(),"it stays on another page")
    pg.tab("focus"); ok(pg.locator(".fcard [data-float]").count()==1,"the focus page has the button too")
    ok(pg.locator(".fcard [data-float]").get_attribute("aria-pressed")=="true","which says the window is open")
    pg.evaluate("()=>{pomo.start-=3*60000;savePomo()}")
    win.locator("[data-fl=skip]").click(); pg.wait_for_timeout(500)
    ok(pg.evaluate("!!pomo.doneAt") and win.locator("[data-fl=break]").count()==1,"done from the window logs it and offers a break: "+text())
    win.locator("[data-fl=break]").click(); pg.wait_for_timeout(300); ok(pg.evaluate("pomo.kind")=="break","the break starts from the window")
    win.locator("[data-fl=skip]").click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("pomo===null") and win.locator("[data-fl=start]").count()==1,"with no timer it offers to start one")
    win.locator("[data-fl=start]").click(); pg.wait_for_timeout(300); ok(pg.evaluate("!!pomo&&pomo.kind==='focus'"),"and starts it")
    pg.evaluate("()=>{pomo.start-=pomo.len+5000;savePomo()}"); pg.wait_for_timeout(1500)
    ok(win.locator("[data-fl=stopat]").count()==1 and "+" in win.locator("#fl-t").inner_text(),"past its end: counts up and asks: "+text())
    win.locator("[data-fl=keep]").click(); pg.wait_for_timeout(200); ok(pg.evaluate("pomo.keep===true"),"carry on from the window")
    pg.click(".fcard [data-float]"); pg.wait_for_timeout(200)
    ok(not there() and pg.locator(".fcard [data-float]").get_attribute("aria-pressed")=="false","the same button closes it")
    pg.click(".fcard [data-pomo-cancel]"); k=opened()
    pg.click("[data-fstart]"); pg.wait_for_timeout(300); ok(not there() and opened()==k,"closed by hand, so the next start stays without it")
    pg.click(".fcard [data-float]"); pg.wait_for_timeout(200)
    pg.reload(); pg.wait_for_timeout(1500)   # the page goes away with the window open: the choice is kept
    pg.tab("focus"); pg.click(".fcard [data-pomo-cancel]"); pg.click("[data-fstart]"); pg.wait_for_timeout(300)
    ok(there(),"after it was left open, starting a timer opens it by itself")
    pg.evaluate("()=>document.getElementById('fakepip').contentWindow.close()"); pg.wait_for_timeout(200)
    ok(pg.locator(".fcard [data-float]").get_attribute("aria-pressed")=="false","closed with its own X, the button knows")
with page(w=1280,init=NONE) as pg:
    pg.locator('[data-pomo]').first.dispatch_event('click'); pg.wait_for_timeout(300)
    ok(pg.is_visible("#pomo") and pg.locator("[data-float]").count()==0,"a browser that cannot do it shows no button")
done()
