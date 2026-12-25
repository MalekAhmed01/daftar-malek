# 25 Dec, six-section review: a coloured note opens on paper with its colour at the edge, like the list; a phone reaches the first note sooner
# (the search is a button until it is needed); search, composer, headings and cards share their two edges.
from harness import *
def seed(pg):
    pg.set_default_timeout(5000); pg.evaluate("Promise.all(notes.map(n=>notesCol.doc(n.id).delete()))"); pg.wait_for_timeout(200); pg.tab("notes")
    for i,(t,c,p) in enumerate([("مشتريات","sand",True),("أفكار فيديو","mint",False),("Meeting notes","",False),("كتاب","coral",False)]):
        pg.evaluate("([i,t,c,p])=>notesCol.doc('r'+i).set({title:t,text:'نص الملاحظة '+i,color:c,labels:i%2?['شغل']:['دراسة'],pinned:p,area:'',review:false,resolved:false,by:'malek',d:today(),createdAt:Date.now()-i*1000,order:i})",[i,t,c,p])
    until(pg,"document.querySelectorAll('.kcard').length===4")
LOOK="s=>{const e=document.querySelector(s),c=getComputedStyle(e);return {bg:c.backgroundColor,w:parseFloat(c.borderRightWidth),line:c.borderRightColor}}"
for w,mode in ((1280,"light"),(1280,"dark"),(700,"light"),(390,"light"),(390,"dark")):
    with page(w,844,mode) as pg:
        seed(pg); got={}
        for i in (1,2,3):
            pg.click(f'.kcard[data-nid="r{i}"] .k-title'); pg.wait_for_timeout(120); got[i]=pg.evaluate(LOOK,"#kmodal .kmod")
            pg.keyboard.press("Escape"); until(pg,"document.querySelector('#kmodal').hidden")
        ok(got[1]["bg"]==got[2]["bg"]==got[3]["bg"],f"{w} {mode}: a coloured note opens on the same paper as a plain one {got}")
        ok(got[1]["w"]>=4 and got[3]["w"]>=4 and got[2]["w"]<=1 and got[1]["line"]!=got[3]["line"],f"{w} {mode}: its colour is a line at the edge")
        card=pg.evaluate(LOOK,'.kcard[data-nid="r1"]'); ok(card["line"]==got[1]["line"],f"{w} {mode}: the same line as in the list")
        plain=pg.evaluate("()=>{kcOpen(false);return getComputedStyle(document.querySelector('#kc')).backgroundColor}"); pg.evaluate("()=>{kc.color='mint';render()}"); c=pg.evaluate(LOOK,"#kc")
        ok(c["bg"]==plain and c["w"]>=4,f"{w} {mode}: a new note in colour too {c}")
EDGE="()=>['.kpage .kcomp','#k-res .k-h','.kgrid.klist .kcard'].map(s=>{const r=document.querySelector(s).getBoundingClientRect();return [Math.round(r.left),Math.round(r.right)]})"
for w in (1600,1280,1000,390):
    with page(w,844) as pg:
        seed(pg); e=pg.evaluate(EDGE); ok(len(set(map(tuple,e)))==1,f"{w}: composer, headings and cards share both edges {e}")
        r=pg.evaluate("()=>{const p=document.querySelector('.kgrid.klist .kcard').getBoundingClientRect(),h=document.querySelector('#k-res .k-h'),g=document.createRange();g.selectNodeContents(h);const vis=[...document.querySelectorAll('.kpage #k-q,.kpage [data-klayout]')].filter(x=>x.offsetParent).map(x=>x.getBoundingClientRect());return [p.right-g.getBoundingClientRect().right,p.left-Math.min(...vis.map(b=>b.left)),innerWidth>600?p.right-Math.max(...vis.map(b=>b.right)):0]}")
        ok(all(abs(x)<=1.5 for x in r),f"{w}: the heading's words, the search and its buttons end on the same edges {r}")
        if w==1280: pg.click(".kpage [data-klayout]"); pg.wait_for_timeout(150); ok(pg.evaluate("(()=>{const h=document.createRange();h.selectNodeContents(document.querySelector('#k-res .k-h'));const c=document.querySelector('.kgrid .kcard').getBoundingClientRect();return Math.abs(h.getBoundingClientRect().right-c.right)<=1.5})()"),"grid: headings start with the cards")
with page(390,844) as pg:
    seed(pg)
    room=pg.evaluate("document.querySelector('.kcard').getBoundingClientRect().top-document.querySelector('.test-flag').getBoundingClientRect().bottom"); ok(room<=210,f"phone: the first note is near the top ({room:.0f}px under the header, it was 286)")
    ok(pg.is_hidden("#k-q"),"phone: no search box until it is asked for")
    b=pg.locator("[data-kfind]").bounding_box(); ok(b["width"]>=40 and b["height"]>=40,f"phone: the search button is easy to press {b}")
    pg.click("[data-kfind]"); ok(pg.evaluate("document.activeElement.id")=="k-q" and pg.locator("[data-kfind]").get_attribute("aria-expanded")=="true","it opens the box, ready to type")
    pg.fill("#k-q","كتاب"); pg.wait_for_timeout(150); ok(pg.locator(".kcard").count()==1,"and finds")
    pg.evaluate("render()"); ok(pg.is_visible("#k-q") and pg.input_value("#k-q")=="كتاب","a redraw keeps the search open")
    pg.click("[data-kfind]"); pg.wait_for_timeout(100); ok(pg.is_hidden("#k-q") and pg.locator(".kcard").count()==4,"pressing again closes it and shows every note")
    ok(pg.evaluate("document.documentElement.scrollWidth<=391"),"phone: nothing wider than the screen")
with page(1280,844) as pg:
    seed(pg); ok(pg.is_visible("#k-q") and pg.is_hidden("[data-kfind]"),"computer: the box is always there, no button")
done()
