from harness import *
# 25 Dec, Malek: a card must not tilt while dragged, the others slide, the drop settles, the page follows.
def seed(pg,n):
    pg.evaluate("notes.slice().forEach(x=>notesCol.doc(x.id).delete())"); pg.wait_for_timeout(200)
    for i in range(n): pg.evaluate(f"notesCol.doc('n{i}').set({{text:'note {i}',area:'',review:false,resolved:false,by:'malek',d:today(),createdAt:Date.now()-{i}*1000}})")
    pg.wait_for_timeout(400); pg.tab("notes"); pg.wait_for_timeout(300)
moving="id=>{const c=document.querySelector(`.kcard[data-nid=\"${id}\"]`);return c.getAnimations().some(a=>!a.transitionProperty&&a.playState==='running')}"
def mid(pg,i):
    b=pg.locator(f'.kcard[data-nid="n{i}"]').bounding_box(); return b["x"]+b["width"]/2,b["y"]+b["height"]/2
with page(1100,900,motion="no-preference") as pg:
    seed(pg,4)
    x,y=mid(pg,0); pg.mouse.move(x,y); pg.mouse.down(); pg.mouse.move(x+30,y+12,steps=5)
    m=pg.evaluate("getComputedStyle(document.querySelector('.kcard.kdragging')).transform")
    v=[float(s) for s in m[m.index("(")+1:-1].split(",")]
    ok(v[:4]==[1,0,0,1],"the dragged card stays straight: "+m)
    tx,ty=mid(pg,2); pg.mouse.move(tx,ty,steps=1)
    ok(pg.evaluate(moving,"n1"),"the other cards slide to their new place")
    pg.wait_for_timeout(400); pg.mouse.move(tx+40,ty+30,steps=2); pg.mouse.up()
    ok(pg.evaluate(moving,"n0"),"the dropped card settles into its place")
    pg.wait_for_timeout(500)
    ok(pg.evaluate("document.querySelector('.kcard[data-nid=\"n0\"]').style.transform")=="","nothing left on the card")
with page(1100,600) as pg:
    seed(pg,25)
    x,y=mid(pg,0); pg.mouse.move(x,y); pg.mouse.down(); pg.mouse.move(x,585,steps=8); pg.wait_for_timeout(600)
    ok(pg.evaluate("scrollY")>100,"holding a card at the bottom edge scrolls the page: "+str(pg.evaluate("scrollY")))
    pg.keyboard.press("Escape"); pg.mouse.up(); pg.wait_for_timeout(200)
    a=pg.evaluate("scrollY"); pg.wait_for_timeout(300); ok(pg.evaluate("scrollY")==a,"scrolling stops with the drag")
done()
