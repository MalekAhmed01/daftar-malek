# 25 Dec, six-section review (13-17): content, countdown and focus on a real touch screen (pointer: coarse, no hover), 390 and 360 wide.
import harness
from harness import *
from content_kit import put
_new=None
def touch(w):
    """page() with a phone's touch screen: the CSS for fingers applies, as it does on a phone and not in a narrow desktop window"""
    from playwright.sync_api import Browser
    global _new; _new=_new or Browser.new_context
    Browser.new_context=lambda self,**k:_new(self,**{**k,"has_touch":True,"is_mobile":True})
    return page(w,844)
LONG="ليه المونتير بيتأخر في التسليم وازاي تتفق معاه من الأول على مواعيد واضحة"
size=lambda pg,s:pg.evaluate("s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)]})",s)
for w in (390,360):
    with touch(w) as pg:
        ok(pg.evaluate("matchMedia('(pointer:coarse)').matches&&!matchMedia('(hover:hover)').matches"),f"{w}: a touch screen")
        put(pg,"videos",{f"v{i}":{"title":LONG if i%2 else "فكرة قصيرة","status":"idea","order":i*100,"f":{},"createdAt":i} for i in range(4)})
        pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(900)
        pg.evaluate("goView('content')"); pg.wait_for_selector(".ct-card")
        cut=pg.evaluate("[...document.querySelectorAll('.ct-card .ct-t')].filter(e=>e.scrollHeight>e.clientHeight+1).length"); ok(cut==0,f"{w}: a title of a dozen words is read whole ({cut} cut)")
        ok(all(a>=44 and b>=44 for a,b in size(pg,".ct-card-mv,.ct-add")),f"{w}: + and … are finger size {size(pg,'.ct-card-mv,.ct-add')[:3]}")
        t=pg.locator(".ct-tools").bounding_box(); ok(t["height"]<=56,f"{w}: the tools are one row, not three: {t['height']}")
        ok(pg.evaluate("document.querySelector('.ct-tools').firstElementChild.matches('[data-ctnew]')"),f"{w}: «فيديو جديد» comes first in the row, for the keyboard too")
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),f"{w}: content no wider than the phone")
        pg.evaluate("()=>{cdnOn=true;cdnReady=true;cdnItems=cdnClean([{id:'a',t:'تسليم',d:ymd(new Date(Date.now()+40*864e5))},{id:'b',t:'رحلة',d:ymd(new Date(Date.now()+90*864e5))}]);goView('countdown')}"); pg.wait_for_selector(".cdn-foot")
        tops=pg.evaluate("[...document.querySelectorAll('.cdn-foot')].map(f=>new Set([...f.querySelectorAll('.cdn-ed')].map(b=>Math.round(b.getBoundingClientRect().top))).size)"); ok(tops==[1,1] or w<375,f"{w}: the three buttons under a countdown share one line {tops}")
        ok(all(a>=44 and b>=44 for a,b in size(pg,".cdn-ed")),f"{w}: and stay easy to press {size(pg,'.cdn-ed')[:3]}")
        pg.evaluate("toast('اتحفظ ✓')"); hit=pg.evaluate("(()=>{const r=document.querySelector('.toast').getBoundingClientRect(),e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return !!(e&&e.closest('.toast'))})()"); ok(not hit,f"{w}: a message does not take the press meant for what is under it")
        pg.evaluate("toast('اتمسح',()=>{window.undone=1})"); ok(all(b>=40 for a,b in size(pg,".toast-undo")),f"{w}: undo is easy to hit {size(pg,'.toast-undo')}"); pg.click(".toast-undo"); ok(pg.evaluate("window.undone")==1,f"{w}: its undo still works")
        pg.evaluate("()=>{sessions.push({id:'zz',date:today(),at:Date.now(),min:25,title:'جلسة'});goView('focus')}"); pg.wait_for_selector("[data-sesdel]")
        ok(all(a>=44 and b>=44 for a,b in size(pg,"[data-sesdel]")),f"{w}: deleting a session is finger size {size(pg,'[data-sesdel]')[:2]}")
        ok(not pg.locator(".fkeys").is_visible(),f"{w}: no keyboard shortcuts on a phone")
with page(800,900) as pg:
    pg.evaluate("goView('content')"); pg.wait_for_timeout(300)
    r=pg.evaluate("(()=>{const e=document.createElement('div');e.className='ct-ask';document.body.append(e);const b=parseFloat(getComputedStyle(e).bottom);e.remove();return b})()"); ok(r>=60,f"a tablet: the question after finishing a video stays above the bottom bar ({r})")
done()
