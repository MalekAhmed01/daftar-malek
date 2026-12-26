# 26 Dec, from the review of #236: the writing box (47_md_editor.js) and what is made from its words. Enter and Tab in a list, a note turned into a list or a task,
# undo after another device wrote, and a long day: the line being written is never behind the buttons or the timer, and a redraw does not move the page.
from harness import *
from md_kit import *
PUT = "([i,t,n])=>{const b=document.getElementById(i);b.focus();b.value=t;b.setSelectionRange(n,n)}"
put = lambda pg, i, t, n: pg.evaluate(PUT, [i, t, n])

def enter_and_tab():
    with page(1280, 900) as pg:
        pg.tab("journal"); ready(pg, "j-text"); pg.click(ED("j-text")); K = pg.keyboard
        for was, at, typed, want in (("- [ ] عيش", 6, "لبن", "- [ ] لبن\n- [ ] عيش"), ("- [x] عيش", 6, "لبن", "- [ ] لبن\n- [x] عيش"), ("- كلام", 2, "قبله", "- قبله\n- كلام"),
                                     ("1. أول\n2. ثان", 3, "قبله", "1. قبله\n2. أول\n3. ثان"), ("- [ ] أول\n- [ ] ثالث", 16, "ثان", "- [ ] أول\n- [ ] ثان\n- [ ] ثالث")):
            put(pg, "j-text", was, at); K.press("Enter"); K.press("ArrowUp"); K.press("End"); K.type(typed); ok(value(pg, "j-text") == want, f"Enter at the start of {was!r} opens a whole item above: {value(pg, 'j-text')!r}")
        put(pg, "j-text", "- [ ] أول\n- [ ] ", 16); K.press("Enter"); ok(value(pg, "j-text") == "- [ ] أول\n", f"Enter in an empty item still ends the list: {value(pg, 'j-text')!r}")
        two = "- أول\n- تاني"; put(pg, "j-text", two, len(two)); K.press("Tab"); one = value(pg, "j-text"); K.press("Tab"); ok(one == "- أول\n    - تاني" == value(pg, "j-text"), f"a second Tab does not break the item: {value(pg, 'j-text')!r}")
        put(pg, "j-text", two, 5); K.press("Tab"); ok(value(pg, "j-text") == two, f"Tab on the first item saves no hidden spaces: {value(pg, 'j-text')!r}")

NOTE = "## المشتريات\n- [x] لبن\n- [ ] عيش\n- **بيض**\n1. ==جبن==\n> اقتباس"
WANT = [["المشتريات", False], ["لبن", True], ["عيش", False], ["بيض", False], ["جبن", False], ["اقتباس", False]]
def made_from_a_note(build):
    with page(1280, 900, **({"build": build} if build else {})) as pg:
        pg.evaluate("t=>Promise.all(['m1','m2'].map(i=>db.collection('notes').doc(i).set({title:'',text:t,createdAt:1})))", NOTE); until(pg, "notes.some(n=>n.id==='m2')"); pg.tab("notes")
        TOG = "i=>{const b=document.createElement('button');b.dataset.ktoggle=i;document.body.append(b);b.click();b.remove()}"; items = lambda i: pg.evaluate("i=>((notes.find(n=>n.id===i)||{}).items||[]).map(x=>[x.t,x.done])", i)
        pg.evaluate(TOG, "m1"); ok(until(pg, "!!notes.find(n=>n.id==='m1').items") and items("m1") == WANT, "from the card: a list has the words, not the signs, and what was ticked: %s" % items("m1"))
        pg.evaluate("kOpen('m2')"); ready(pg, "km-text"); pg.evaluate(TOG, "m2"); ok(until(pg, "!!notes.find(n=>n.id==='m2').items") and items("m2") == WANT, "from the open note too: %s" % items("m2")); pg.evaluate("kClose()")
        pg.evaluate("kcOpen(false)"); ready(pg, "n-text"); put(pg, "n-text", NOTE, 0); pg.evaluate("document.getElementById('n-text').dispatchEvent(new Event('input',{bubbles:true}))"); pg.evaluate("()=>{const b=document.createElement('button');b.dataset.kclist='1';document.body.append(b);b.click();b.remove()}"); ok(pg.evaluate("kc.items.map(x=>[x.t,x.done])") == WANT, "and from a new note"); pg.evaluate("kc={...kc,open:false}")
        pg.evaluate("t=>db.collection('notes').doc('m3').set({title:'',text:t,createdAt:1})", NOTE); until(pg, "notes.some(n=>n.id==='m3')"); pg.evaluate("()=>{const b=document.createElement('button');b.dataset.ntask='m3';document.body.append(b);b.click();b.remove()}")
        ok(pg.input_value("#f-title") == "المشتريات لبن عيش بيض جبن اقتباس", "a task made from it has a plain title: " + pg.input_value("#f-title")); pg.evaluate("closeEditor()")
        ok(pg.evaluate("searchHits('بيض').flatMap(g=>g[2]).filter(h=>h.k==='note:m3').map(h=>h.title).join()").replace("<mark>", "").replace("</mark>", "").find("**") < 0, "search shows the words")

def undo_after_another_device():
    with page(1280, 900) as pg:
        pg.tab("journal"); ready(pg, "j-text"); t = "أول\nكلام مهم جداً\nآخر"; put(pg, "j-text", t, 0); pg.wait_for_timeout(700)
        at = t.index("مهم"); pg.evaluate("([a,b])=>document.getElementById('j-text').setSelectionRange(a,b)", [at, at + 4]); pg.keyboard.press("Backspace"); cur = pg.evaluate("document.getElementById('j-text').selectionStart")
        pg.evaluate("()=>{const b=document.getElementById('j-text');b.value='من الهاتف فوق\\n'+b.value+'\\nمن الهاتف تحت'}"); ok(pg.evaluate("document.getElementById('j-text').selectionStart") == cur + len("من الهاتف فوق\n"), "the cursor stays at its word")
        pg.keyboard.press("ControlOrMeta+z"); ok(value(pg, "j-text") == "من الهاتف فوق\n" + t + "\nمن الهاتف تحت", f"undo puts the word back in its own line: {value(pg, 'j-text')!r}")

SEEN = """()=>{const c=document.querySelector('.mdx-box[data-md="j-text"] .cm-cursor')||null,s=getSelection().getRangeAt(0).getBoundingClientRect(),b=document.querySelector('.md-day .md-bar').getBoundingClientRect(),
  p=document.getElementById('pomo'),t=document.querySelector('.tabs');const low=[p,t].filter(x=>x&&!x.hidden&&getComputedStyle(x).position==='fixed'&&x.getBoundingClientRect().height&&x.getBoundingClientRect().top>innerHeight/2).map(x=>x.getBoundingClientRect().top);
  return {top:s.top,bottom:s.bottom,bar:b.bottom,low:Math.min(innerHeight,...low)}}"""
def long_day(w, h):
    with page(w, h) as pg:
        pg.evaluate("()=>{pomo={id:'',title:'',kind:'focus',start:Date.now(),len:1500000};savePomo();paintPomo()}"); pg.tab("journal"); ready(pg, "j-text"); t = "\n".join("سطر رقم %d" % i for i in range(1, 81)); put(pg, "j-text", t, len(t)); pg.keyboard.type("!"); pg.wait_for_timeout(300)
        r = pg.evaluate(SEEN); ok(r["bottom"] <= r["low"] + 1, "%d: the last line is above the timer bar: %s" % (w, r))
        for _ in range(45): pg.keyboard.press("ArrowUp")
        pg.wait_for_timeout(300); r = pg.evaluate(SEEN); ok(r["top"] >= r["bar"] - 1, "%d: going up, the line is below the buttons: %s" % (w, r))
        pg.evaluate("n=>document.getElementById('j-text').setSelectionRange(n,n)", len(t)); pg.wait_for_timeout(200); pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(200); pg.evaluate("render()"); pg.wait_for_timeout(500); ok(pg.evaluate("scrollY") < 5, "%d: a redraw does not pull the page to the cursor: %s" % (w, pg.evaluate("scrollY")))

only = sys.argv[1:]
for f, a in ((enter_and_tab, ()), (made_from_a_note, (None,)), (made_from_a_note, (SB_BUILD,)), (undo_after_another_device, ()), (long_day, (1280, 800)), (long_day, (390, 844))):
    if only and f.__name__ not in only: continue
    try: f(*a)
    except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e)[:300]))
done()
