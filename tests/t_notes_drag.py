from harness import *
NS=[("ك1","اول نوت"),("ك2","تاني نوت"),("ك3","تالت نوت"),("ك4","رابع نوت"),("ك5","خامس نوت")]
def seed(pg):
    pg.evaluate("notes.slice().forEach(n=>notesCol.doc(n.id).delete())"); pg.wait_for_timeout(200)
    for i,(id,t) in enumerate(NS): pg.evaluate(f"notesCol.doc('{id}').set({{text:'{t}',area:'',review:false,resolved:false,by:'malek',d:today(),createdAt:Date.now()-{i}*1000}})")
    pg.wait_for_timeout(300); pg.tab("notes"); pg.wait_for_timeout(200)
order=lambda pg:pg.evaluate("[...document.querySelector('[data-kgrid=rest]')._ids]")
with page(1100,900) as pg:
    seed(pg)
    pg.click("[data-klayout]"); pg.wait_for_timeout(200)   # 25 Dec: the list is the default; this checks the grid
    ok(order(pg)==["ك1","ك2","ك3","ك4","ك5"],"newest first: "+str(order(pg)))
    nc=pg.locator("[data-kgrid=rest] .kcol").count(); ok(nc>=2,f"columns on a wide screen: {nc}")
    ok(pg.evaluate("[...document.querySelectorAll('[data-kgrid=rest] .kcol')].map(c=>[...c.children].map(x=>x.dataset.nid))")==[["ك1","ك3","ك5"][:3],["ك2","ك4"]] if nc==2 else True,"cards go round the columns (row by row)")
    pg.screenshot(path=S+"/kdrag_before.png")
    # mouse drag: first card onto the third
    a=pg.locator('.kcard[data-nid="ك1"] .k-text').bounding_box(); b=pg.locator('.kcard[data-nid="ك3"]').bounding_box()
    pg.mouse.move(a["x"]+a["width"]/2,a["y"]+a["height"]/2); pg.mouse.down(); pg.mouse.move(a["x"]+a["width"]/2+40,a["y"]+30,steps=5)
    ok(pg.locator(".kcard.kdragging").count()==1,"card lifts while dragging")
    pg.mouse.move(b["x"]+b["width"]/2,b["y"]+b["height"]/2,steps=12); pg.wait_for_timeout(200); pg.mouse.move(b["x"]+b["width"]/2+2,b["y"]+b["height"]/2,steps=2)
    pg.screenshot(path=S+"/kdrag_during.png"); pg.mouse.up(); pg.wait_for_timeout(1500)
    o=order(pg); ok(o.index("ك1")==2,"dropped in the third place: "+str(o))
    ok(pg.locator("#kmodal").is_hidden(),"a drag doesn't open the note")
    db=pg.gh.load_json("notes"); saved=sorted(db,key=lambda k:db[k].get("order",-db[k]["createdAt"]))
    ok(saved==o,"order saved: "+str(saved))
    pg.evaluate("render()"); pg.wait_for_timeout(100); ok(order(pg)==o,"order kept after re-render")
    # a plain click still edits
    pg.wait_for_timeout(400); pg.click('.kcard[data-nid="ك2"] .k-text'); pg.wait_for_timeout(150); ok(pg.locator("#kmodal").is_visible() and pg.input_value("#km-text")=="تاني نوت","click still opens the note"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    # Esc cancels a drag
    a=pg.locator('.kcard[data-nid="ك5"] .k-text').bounding_box(); b=pg.locator('.kcard[data-nid="ك2"]').bounding_box()
    pg.mouse.move(a["x"]+a["width"]/2,a["y"]+a["height"]/2); pg.mouse.down(); pg.mouse.move(b["x"]+20,b["y"]+20,steps=10); pg.wait_for_timeout(200); pg.keyboard.press("Escape"); pg.mouse.up(); pg.wait_for_timeout(300)
    ok(order(pg)==o,"Esc puts it back")
    # pin
    pg.wait_for_timeout(500); pg.locator('.kcard[data-nid="ك4"]').hover(); pg.click('.kcard [data-npin="ك4"]'); pg.wait_for_timeout(1400)
    ok(pg.gh.load_json("notes")["ك4"]["pinned"] is True and pg.evaluate("[...document.querySelector('[data-kgrid=pin]')._ids]")==["ك4"],"pinned goes to «مثبتة»")
    ok("مثبتة" in pg.inner_text("#view") and "التانية" in pg.inner_text("#view"),"Keep-like headers")
    pg.screenshot(path=S+"/kdrag_pin.png")
with page(390,844) as pg:
    seed(pg)
    pg.click("[data-klayout]"); pg.wait_for_timeout(200)   # 25 Dec: the list is the default; this checks the grid
    ok(pg.locator("[data-kgrid=rest] .kcol").count()==2,"phone grid: two columns")
    # long press then drag (touch pointer events)
    pg.evaluate("""async()=>{const c=document.querySelector('.kcard[data-nid="ك1"] .k-text'),t=document.querySelector('.kcard[data-nid="ك3"]');
      const r=c.getBoundingClientRect(),q=t.getBoundingClientRect();const P=(type,x,y,el)=>(el||document).dispatchEvent(new PointerEvent(type,{pointerType:'touch',clientX:x,clientY:y,bubbles:true,button:0,isPrimary:true}));
      P('pointerdown',r.left+r.width/2,r.top+5,c);await new Promise(z=>setTimeout(z,450));
      for(let i=1;i<=10;i++){P('pointermove',r.left+20,r.top+5+(q.top+q.height/2-r.top-5)*i/10);await new Promise(z=>setTimeout(z,30))}
      await new Promise(z=>setTimeout(z,200));P('pointermove',r.left+21,q.top+q.height/2+2);P('pointerup',r.left+21,q.top+q.height/2+2)}""")
    pg.wait_for_timeout(500); o=order(pg); ok(o.index("ك1")==2,"phone: hold and drag reorders: "+str(o))
    pg.evaluate("""async()=>{const c=document.querySelector('.kcard[data-nid="ك2"] .k-text');const r=c.getBoundingClientRect();const P=(type,x,y,el)=>(el||document).dispatchEvent(new PointerEvent(type,{pointerType:'touch',clientX:x,clientY:y,bubbles:true,button:0}));
      P('pointerdown',r.left+r.width/2,r.top+5,c);P('pointermove',r.left+20,r.top+60);await new Promise(z=>setTimeout(z,450));P('pointerup',r.left+20,r.top+60)}""")
    pg.wait_for_timeout(300); ok(order(pg)==o and pg.locator(".kcard.kdragging").count()==0,"phone: a quick swipe scrolls, doesn't drag")
    pg.screenshot(path=S+"/kdrag_m.png")
done()
