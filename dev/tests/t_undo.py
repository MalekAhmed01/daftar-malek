import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done
# 30 Nov 2026: Ctrl/Cmd+Z on the script page (v3parts/zzzzzzzzzzzzzzzzzzz_undo.py)
VID = {"v1": {"title": "فيديو تجربة", "status": "idea", "order": 100, "f": {}, "createdAt": 1700000001000, "updatedAt": 1700000001000}}
BL = [{"id": "b1", "t": "h", "x": "Hook", "c": "green"}, {"id": "b2", "t": "p", "x": "جملة الهوك"},
      {"id": "b3", "t": "h", "x": "Value", "c": "green"}, {"id": "b4", "t": "p", "x": "القيمة"},
      {"id": "b5", "t": "h", "x": "CTA", "c": "green"}]
SCR = {"v1": {"blocks": BL, "at": 1700000001000}}

def texts(pg): return pg.evaluate("ctEd().blocks.map(b=>b.t+':'+b.x)")

with page(1440, 900, scheme="light") as pg:
    pg.set_default_timeout(5000)
    pg.gh.put_text("data/videos.json", json.dumps(VID, ensure_ascii=False, indent=1) + "\n", "seed")
    pg.gh.put_text("data/videoscripts.json", json.dumps(SCR, ensure_ascii=False, indent=1) + "\n", "seed")
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache');")
    pg.reload(); pg.wait_for_timeout(900)
    pg.click('#side-list [data-nav="content"]'); pg.wait_for_timeout(300)
    pg.click('.ct-card[data-vid="v1"]'); pg.wait_for_timeout(600)
    start = texts(pg)
    ok(len(start) == 5, "the script opened with 5 blocks " + str(start))
    mod = "Meta" if sys.platform == "darwin" else "Control"

    # 1. Enter at the START of a filled heading: the heading stays, an empty line goes above it
    pg.evaluate("ctFocusAt('b3',0)"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
    t = texts(pg)
    ok(len(t) == 6 and t[2] == "p:" and t[3] == "h:Value", "Enter at the start adds an empty line above and keeps the heading " + str(t))
    pg.keyboard.press(mod + "+z"); pg.wait_for_timeout(250)
    ok(texts(pg) == start, "Ctrl+Z undoes it " + str(texts(pg)))
    pg.keyboard.press(mod + "+Shift+z"); pg.wait_for_timeout(250)
    ok(len(texts(pg)) == 6, "Ctrl+Shift+Z redoes it")
    pg.keyboard.press(mod + "+z"); pg.wait_for_timeout(250)

    # 2. moving a block by the handle, then undo
    pg.evaluate("""()=>{const ed=ctEd();const i=ed.blocks.findIndex(b=>b.id==='b3');const [m]=ed.blocks.splice(i,1);ed.blocks.splice(4,0,m);ctChanged(false);ctRenderBlocks(null)}""")
    ok(texts(pg) != start, "block moved " + str(texts(pg)))
    pg.click('#ct-blocks [data-ctbk="b2"]'); pg.keyboard.press(mod + "+z"); pg.wait_for_timeout(250)
    ok(texts(pg) == start, "Ctrl+Z puts the moved block back " + str(texts(pg)))

    # 3. the real handle drag (mouse), then undo
    g = pg.locator('#ct-blocks [data-ctgrip="b3"]').bounding_box()
    tgt = pg.locator('#ct-blocks [data-ctbk="b5"]').bounding_box()
    pg.mouse.move(g["x"] + g["width"] / 2, g["y"] + g["height"] / 2); pg.mouse.down()
    pg.mouse.move(g["x"] + 5, g["y"] + 40, steps=4); pg.mouse.move(tgt["x"] + 20, tgt["y"] + tgt["height"] + 30, steps=8); pg.mouse.up()
    pg.wait_for_timeout(300)
    moved = texts(pg)
    ok(moved != start, "dragging by the handle moved the block " + str(moved))
    pg.keyboard.press(mod + "+z"); pg.wait_for_timeout(250)
    ok(texts(pg) == start, "Ctrl+Z after the handle drag puts it back (focus was not in the page) " + str(texts(pg)))

    # 4. typing is undone in one step per burst, not letter by letter
    pg.evaluate("ctFocusAt('b2',null)"); pg.keyboard.type(" وزيادة كتير"); pg.wait_for_timeout(200)
    ok("وزيادة كتير" in texts(pg)[1], "typed " + str(texts(pg)[1]))
    pg.keyboard.press(mod + "+z"); pg.wait_for_timeout(250)
    ok(texts(pg) == start, "one Ctrl+Z removes the whole burst of typing " + str(texts(pg)))

    # 5. convert + delete then two undos; the saved script follows
    pg.evaluate("()=>{const b=ctEd().blocks.find(x=>x.id==='b4');b.t='li';ctChanged(false);ctRenderBlocks('b4')}")
    pg.evaluate("()=>{const ed=ctEd();ed.blocks.splice(0,1);ctChanged(false);ctRenderBlocks(null)}")
    ok(len(texts(pg)) == 4, "block deleted")
    pg.keyboard.press(mod + "+z"); pg.keyboard.press(mod + "+z"); pg.wait_for_timeout(300)
    ok(texts(pg) == start, "two undos bring back the delete and the conversion " + str(texts(pg)))
    pg.keyboard.press(mod + "+z"); pg.wait_for_timeout(200)
    ok(texts(pg) == start, "undo at the beginning of history does nothing")
    pg.wait_for_timeout(1200)
    saved = [b["t"] + ":" + b["x"] for b in pg.gh.load_json("videoscripts")["v1"]["blocks"]]
    ok(saved == start, "the saved script matches after undo " + str(saved))

    # 6. Ctrl+Z inside the video title field is not hijacked
    pg.evaluate("document.getElementById('ct-blocks').blur()")
    r = pg.evaluate("""()=>{const i=document.querySelector('#ct-panel input[type=text],#ct-panel input:not([type])');if(!i)return 'no-input';
      const e=new KeyboardEvent('keydown',{key:'z',code:'KeyZ',ctrlKey:true,bubbles:true,cancelable:true});i.focus();i.dispatchEvent(e);return e.defaultPrevented}""")
    ok(r == False or r == "no-input", "Ctrl+Z in an ordinary text field is left to the browser " + str(r))
done()
