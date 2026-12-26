# 26 Dec: a note open on two devices keeps the words of both. It was written whole, so the last save replaced the other device's words and nobody was told.
# Each part runs in both stores: here on GitHub, in an account from t_notes_two_devices_supabase.py, so the two run side by side. «other» is the other device's save: this page has not heard of it before it asks (db.poll).
import json, sys
from harness import *
from md_kit import ED, ready, value

OLD = "سطر أول\nسطر ثان\nسطر ثالث"
ITEMS = [{"id": "i1", "t": "لبن", "done": False}, {"id": "i2", "t": "عيش", "done": False}, {"id": "i3", "t": "جبنة", "done": False}]
BASE = {"title": "مشترك", "area": "", "review": False, "resolved": False, "by": "malek", "createdAt": 1, "order": -9e14}
LAPTOP, PHONE = (1280, 900), (390, 844)


def notes(pg): return pg.gh.load_json("notes")
def write(pg, all_): pg.gh.put_text("data/notes.json", json.dumps(all_, ensure_ascii=False))
def other(pg, i="k1", **f): write(pg, {**notes(pg), i: {**notes(pg)[i], **f}})
def asks(pg): pg.evaluate("db.poll()")
def saved(pg): return until(pg, "!db.busy()", 9000)
def items(pg): return [x["t"] for x in notes(pg)["k1"]["items"]]
def rows(pg): return pg.evaluate("[...document.querySelectorAll('#kmodal [data-kli]')].map(i=>i.value)")
def cursor(pg, a, b=None): pg.evaluate("([a,b])=>{const t=document.getElementById('km-text');t.focus();t.setSelectionRange(a,b)}", [a, a if b is None else b])
def at(pg): return pg.evaluate("document.getElementById('km-text').selectionStart")
def takes(pg, js, m): ok(until(pg, js, 5000), m)
def close(pg): pg.click("#kmodal [data-kmclose]"); saved(pg)


def start(pg, **f):
    write(pg, {**notes(pg), "k1": {**BASE, "text": OLD, **f}}); pg.evaluate("goView('notes')"); asks(pg)
    until(pg, "notes.some(n=>n.id==='k1')"); pg.evaluate("kOpen('k1')")
    if "items" not in f: ready(pg, "km-text")


def both_sides(kw):
    """the case that was reported: one adds at the end and saves, the other adds at the start and saves"""
    for how in ("close", "hidden"):
        with page(*LAPTOP, **kw) as pg:
            start(pg); cursor(pg, 0); pg.keyboard.type("من هنا "); other(pg, text=OLD + "\nمن الجهاز الآخر")
            if how == "close": close(pg)
            else: pg.evaluate("kSave()"); saved(pg)
            ok(notes(pg)["k1"]["text"] == "من هنا " + OLD + "\nمن الجهاز الآخر", f"{how}: the words of both are stored: {notes(pg)['k1']['text']!r}")
            if how == "hidden": takes(pg, "/الآخر/.test(document.getElementById('km-text').value)", "and the open note shows the other's words")
            ok(notes(pg)["k1"]["title"] == "مشترك", "the title stays")


def same_line(kw):
    with page(*LAPTOP, **kw) as pg:
        start(pg); cursor(pg, len("سطر أول")); pg.keyboard.type(" هنا"); other(pg, text=OLD.replace("أول", "أول هناك")); pg.evaluate("kSave()"); saved(pg)
        ok(notes(pg)["k1"]["text"] == "سطر أول هناك\nسطر أول هنا\nسطر ثان\nسطر ثالث", f"the same line on both: both versions are kept: {notes(pg)['k1']['text']!r}")
        pg.keyboard.type("!"); pg.evaluate("kSave()"); saved(pg)
        ok(notes(pg)["k1"]["text"] == "سطر أول هناك\nسطر أول هنا!\nسطر ثان\nسطر ثالث", f"once: the next save doubles nothing: {notes(pg)['k1']['text']!r}")


def open_window(kw):
    """the note stays open while the other device saves above and below the cursor"""
    with page(*LAPTOP, **kw) as pg:
        start(pg); end = len("سطر أول\nسطر ثان"); cursor(pg, end); pg.keyboard.type(" وزيادة"); mine = OLD.replace("ثان", "ثان وزيادة")
        other(pg, text="فوق\n" + OLD + "\nتحت"); asks(pg)
        takes(pg, "/تحت/.test(document.getElementById('km-text').value)", "the open note takes the other's words while the cursor is in it")
        ok(value(pg, "km-text") == "فوق\n" + mine + "\nتحت", f"next to what is typed here: {value(pg, 'km-text')!r}")
        ok(at(pg) == len("فوق\n") + end + len(" وزيادة"), f"the cursor stays where the typing was: {at(pg)}")
        pg.keyboard.type("!"); ok("ثان وزيادة!\n" in value(pg, "km-text"), "and the next letter goes there")
        pg.keyboard.press("ControlOrMeta+z"); ok(value(pg, "km-text") == "فوق\n" + mine + "\nتحت", f"undo takes back that letter: {value(pg, 'km-text')!r}")
        pg.keyboard.press("ControlOrMeta+z"); ok(value(pg, "km-text") == "فوق\n" + OLD + "\nتحت", f"and then what was typed before the other's words came, not those: {value(pg, 'km-text')!r}")
        pg.keyboard.press("ControlOrMeta+Shift+Z"); pg.keyboard.press("ControlOrMeta+Shift+Z"); ok(value(pg, "km-text") == "فوق\n" + mine.replace("وزيادة", "وزيادة!") + "\nتحت", f"redo puts both back: {value(pg, 'km-text')!r}")
        close(pg); ok(notes(pg)["k1"]["text"] == "فوق\n" + mine.replace("وزيادة", "وزيادة!") + "\nتحت", f"and that is what is stored: {notes(pg)['k1']['text']!r}")
    with page(*LAPTOP, **kw) as pg:   # at the very start of the text
        start(pg); cursor(pg, 0); other(pg, text="فوق\n" + OLD); asks(pg); takes(pg, "/فوق/.test(document.getElementById('km-text').value)", "nothing typed: taken too")
        ok(at(pg) == len("فوق\n"), f"a cursor at the start of its line stays on that line: {at(pg)}")


def plain_box(kw):
    """the editor's file did not load: the plain box"""
    with page(*LAPTOP, **kw) as pg:
        pg.context.route("**/vendor/codemirror-*/**", lambda r: r.abort()); pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(900)
        write(pg, {**notes(pg), "k1": {**BASE, "text": OLD}}); pg.evaluate("goView('notes')"); asks(pg); until(pg, "notes.some(n=>n.id==='k1')"); pg.evaluate("kOpen('k1')")
        cursor(pg, 7); pg.keyboard.type("!"); other(pg, title="عنوان جديد", text="فوق\n" + OLD); asks(pg)
        takes(pg, "/فوق/.test(document.getElementById('km-text').value)", "the plain box takes the words")
        ok(value(pg, "km-text") == "فوق\nسطر أول!\nسطر ثان\nسطر ثالث" and at(pg) == len("فوق\nسطر أول!"), f"and keeps its cursor, also when the title changed: {at(pg)}")
        ok(pg.input_value("#km-title") == "عنوان جديد", "the new title is shown")


def composing(kw):
    with page(*LAPTOP, **kw) as pg:
        start(pg); cursor(pg, 3)
        ev = lambda n: "()=>{document.querySelector('#kmodal .cm-content').dispatchEvent(new CompositionEvent('%s',{bubbles:true}))}" % n
        pg.evaluate(ev("compositionstart")); other(pg, text="فوق\n" + OLD); asks(pg); until(pg, "/فوق/.test(notes.find(n=>n.id==='k1').text)"); pg.wait_for_timeout(200)
        ok(value(pg, "km-text") == OLD, "a word that is being composed is not cut"); pg.evaluate(ev("compositionend"))
        takes(pg, "/فوق/.test(document.getElementById('km-text').value)", "and the other's words come when it is finished")
        pg.evaluate(ev("compositionstart"))   # saved twice in the middle of a long word
        for w in ("كل", "كلمة"): pg.evaluate("t=>{const b=document.getElementById('km-text');b.value=t;b.dispatchEvent(new Event('input',{bubbles:true}));return kSave()}", "فوق\n" + OLD + w); saved(pg)
        ok(notes(pg)["k1"]["text"] == "فوق\n" + OLD + "كلمة", f"two saves in one word: the line is there once: {notes(pg)['k1']['text']!r}")


def list_items(kw):
    with page(*LAPTOP, **kw) as pg:
        start(pg, text="", items=ITEMS); pg.fill('[data-kli="km|0"]', "لبن كامل"); pg.click('[data-klx="km|2"]')
        pg.fill('[data-klnew="km"]', "من هنا"); pg.press('[data-klnew="km"]', "Enter")
        other(pg, items=[ITEMS[0], {**ITEMS[1], "done": True}, ITEMS[2], {"id": "x9", "t": "من هناك", "done": False}]); close(pg)
        ok(sorted(items(pg)) == sorted(["لبن كامل", "عيش", "من هنا", "من هناك"]), f"items added on both are kept, the removed one is gone: {items(pg)}")
        ok([x["done"] for x in notes(pg)["k1"]["items"] if x["id"] == "i2"] == [True], "and the other's tick")
    with page(*LAPTOP, **kw) as pg:   # the open list
        start(pg, text="", items=ITEMS); pg.click('[data-kli="km|1"]'); pg.evaluate("document.activeElement.setSelectionRange(2,2)"); pg.keyboard.type("X")
        other(pg, items=[{"id": "x9", "t": "من هناك", "done": False}, *ITEMS]); asks(pg)
        takes(pg, "[...document.querySelectorAll('#kmodal [data-kli]')].some(i=>i.value==='من هناك')", "the open list shows the other's item")
        pg.keyboard.type("Y"); ok(rows(pg) == ["من هناك", "لبن", "عيXYش", "جبنة"], f"and the cursor stays in its item: {rows(pg)}")
        close(pg); ok(items(pg) == ["من هناك", "لبن", "عيXYش", "جبنة"], f"stored as shown: {items(pg)}")
    with page(*LAPTOP, **kw) as pg:   # words in an item that the other removed
        start(pg, text="", items=ITEMS); pg.fill('[data-kli="km|1"]', "عيش بلدي"); other(pg, items=[ITEMS[0], ITEMS[2]]); close(pg)
        ok(items(pg) == ["لبن", "عيش بلدي", "جبنة"], f"an item written here and removed there stays: {items(pg)}")
    with page(*LAPTOP, **kw) as pg:   # a tick on the card, from an old copy of the list
        start(pg, text="", items=ITEMS); close(pg); other(pg, items=[*ITEMS, {"id": "x9", "t": "من هناك", "done": False}])
        pg.click('.kcard[data-nid="k1"] [data-kcheck="k1|i1"]'); pg.wait_for_timeout(100); saved(pg)
        ok(items(pg) == ["لبن", "عيش", "جبنة", "من هناك"] and notes(pg)["k1"]["items"][0]["done"], f"a tick on the card keeps the other's new item: {items(pg)}")
    with page(*LAPTOP, **kw) as pg:   # rows without ids of their own cannot be told apart: written whole, as before
        start(pg, text="", items=[{"t": "أ", "done": False}, {"t": "ب", "done": False}]); pg.fill('[data-kli="km|1"]', "ب٢"); close(pg)
        ok(items(pg) == ["أ", "ب٢"], f"an old list without ids loses nothing: {items(pg)}")


def other_kind(kw):
    """the other device turned the text into a list, or the list into a text, while words were typed here"""
    with page(*LAPTOP, **kw) as pg:
        start(pg); cursor(pg, len(OLD)); pg.keyboard.type("\nكلام هنا"); other(pg, text="", items=[{**ITEMS[0], "t": x, "id": "z%d" % i} for i, x in enumerate(OLD.split("\n"))]); asks(pg)
        takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===4", f"the typed line becomes an item"); close(pg)
        ok(items(pg) == [*OLD.split("\n"), "كلام هنا"] and notes(pg)["k1"]["items"][0]["id"] == "z0", f"and is stored: {items(pg)}")
    with page(*LAPTOP, **kw) as pg:
        start(pg, text="", items=ITEMS); pg.fill('[data-klnew="km"]', "كلام هنا"); other(pg, text="لبن\nعيش\nجبنة", items=None); asks(pg)
        takes(pg, "document.getElementById('km-text')&&/كلام هنا/.test(document.getElementById('km-text').value)", "the typed item becomes a line"); close(pg)
        ok(notes(pg)["k1"]["text"] == "لبن\nعيش\nجبنة\nكلام هنا", f"and is stored: {notes(pg)['k1']['text']!r}")


def both_kinds(kw):
    """the same, but this page saves before it hears of it: what is stored is a list and a text at once, and nothing of it may be out of sight"""
    JOINED = "t=>kOne({id:'q',items:[],text:t}).items[0].id"   # the id that every device gives this line
    LINES = [{"id": "z%d" % i, "t": x, "done": False} for i, x in enumerate(OLD.split("\n"))]
    with page(*LAPTOP, **kw) as pg:   # words typed here, a list there
        start(pg); cursor(pg, len(OLD)); pg.keyboard.type("\nكلام هنا"); other(pg, text="", items=LINES); pg.evaluate("kSave()"); saved(pg)
        takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===4", "the note becomes the list, with the typed line in it")
        ok(rows(pg) == [*OLD.split("\n"), "كلام هنا"], f"nothing is missing: {rows(pg)}"); pg.fill('[data-klnew="km"]', "بعدها"); close(pg)
        k = notes(pg)["k1"]; ok(items(pg) == [*OLD.split("\n"), "كلام هنا", "بعدها"] and k["text"] == "", f"the next save makes it one list: {items(pg)} {k['text']!r}")
    with page(*LAPTOP, **kw) as pg:   # an item added here, a text there
        start(pg, text="", items=ITEMS); pg.fill('[data-klnew="km"]', "كلام هنا"); other(pg, text="لبن\nعيش\nجبنة\nمن هناك", items=None); close(pg); asks(pg)
        CARD = """document.querySelector('.kcard[data-nid="k1"]').innerText"""   # drawn a moment after the answer arrives
        ok(until(pg, "['كلام هنا','لبن','عيش','جبنة','من هناك'].every(x=>" + CARD + ".includes(x))"), f"a list here, a text there: the card shows all of it: {pg.evaluate(CARD)!r}")
    with page(*LAPTOP, **kw) as pg:   # both devices show the joined list, and each adds an item to it
        start(pg, text="", items=ITEMS); other(pg, text="سطر هناك"); asks(pg); takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===4", "a list with a line beside it: both show")
        pg.fill('[data-klnew="km"]', "من هنا"); other(pg, text="", items=[*ITEMS, {"id": pg.evaluate(JOINED, "سطر هناك"), "t": "سطر هناك", "done": False}, {"id": "x9", "t": "من هناك", "done": False}]); close(pg)
        ok(sorted(items(pg)) == sorted(["لبن", "عيش", "جبنة", "سطر هناك", "من هنا", "من هناك"]), f"both items stay, nothing twice: {items(pg)}")
    with page(*LAPTOP, **kw) as pg:   # the joined line is edited here, and saved as it was there
        start(pg, text="", items=ITEMS); other(pg, text="سطر هناك"); asks(pg); takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===4", "a joined list again")
        pg.fill('[data-kli="km|3"]', "سطر هناك وزيادة"); other(pg, text="", items=[*ITEMS, {"id": pg.evaluate(JOINED, "سطر هناك"), "t": "سطر هناك", "done": False}]); close(pg)
        ok(items(pg) == ["لبن", "عيش", "جبنة", "سطر هناك وزيادة"], f"the words added to it stay: {items(pg)}")
    with page(*LAPTOP, **kw) as pg:   # the same line stands at another place on the other device
        start(pg, text="", items=ITEMS); other(pg, text="بيض\nحليب"); asks(pg); takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===5", "two joined lines")
        pg.fill('[data-klnew="km"]', "خبز"); other(pg, text="", items=[*ITEMS, {"id": pg.evaluate(JOINED, "حليب"), "t": "حليب", "done": False}]); close(pg)
        ok(sorted(items(pg)) == sorted(["لبن", "عيش", "جبنة", "بيض", "حليب", "خبز"]), f"each is there once: {items(pg)}")
    with page(*LAPTOP, **kw) as pg:   # the other's text comes while a word is composed here, and the note is saved before the word is finished
        start(pg, text="", items=ITEMS); BOX = "document.querySelector('[data-kli=\"km|0\"]')"; pg.click('[data-kli="km|0"]')
        pg.evaluate("()=>{const b=" + BOX + ";b.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));b.value='لبن كا';b.dispatchEvent(new Event('input',{bubbles:true}))}")
        other(pg, text="حليب "); asks(pg); until(pg, "notes.find(n=>n.id==='k1').items.length===4"); pg.evaluate("kSave()"); saved(pg)
        k = notes(pg)["k1"]; ok("حليب" in items(pg) + [k["text"].strip()] and "لبن كا" in items(pg), f"nothing of it is lost: {items(pg)} {k['text']!r}")
        pg.evaluate("()=>{" + BOX + ".dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}))}"); takes(pg, "[...document.querySelectorAll('#kmodal [data-kli]')].some(i=>i.value==='حليب')", "and it shows when the word is finished")
    with page(*LAPTOP, **kw) as pg:   # an item and a line that differ by a space
        start(pg, text="", items=[{**ITEMS[0], "t": "لبن "}]); other(pg, text="لبن\nعيش"); asks(pg); takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length>1", "a list with two lines beside it"); ok(rows(pg) == ["لبن ", "عيش"], f"what is an item already does not show twice: {rows(pg)}")
    with page(*LAPTOP, **kw) as pg:   # turned into a list here, while the other added a line
        start(pg); other(pg, text=OLD + "\nمن هناك"); pg.click('#kmodal [data-kmenu^="more|"]'); pg.click('[data-ktoggle="k1"]'); saved(pg)
        takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===4", "a text turned into a list keeps the line the other added"); ok(rows(pg) == [*OLD.split("\n"), "من هناك"], f"as an item: {rows(pg)}")


def spaces(kw):
    """a space or an empty line at the end is not a change of that line: a phone's keyboard puts one after every word"""
    for first in (True, False):
        with page(*LAPTOP, **kw) as pg:
            start(pg, text="كلام"); cursor(pg, 4); pg.keyboard.type(" هنا "); m = "saved with the space" if first else "the space comes after the save"
            if not first: pg.keyboard.press("Backspace")
            pg.evaluate("kSave()"); saved(pg)
            if not first: pg.keyboard.type(" ")
            other(pg, text="كلام هنا وهناك"); asks(pg); takes(pg, "/وهناك/.test(document.getElementById('km-text').value)", f"{m}: the other's words come")
            ok(value(pg, "km-text") == "كلام هنا وهناك", f"{m}: the line is not doubled: {value(pg, 'km-text')!r}"); close(pg)
            ok(notes(pg)["k1"]["text"] == "كلام هنا وهناك", f"{m}: nor in the store: {notes(pg)['k1']['text']!r}")
    with page(*LAPTOP, **kw) as pg:   # an empty line opened for the next words
        start(pg); cursor(pg, len(OLD)); pg.keyboard.press("Enter"); other(pg, text=OLD + "\nتحت"); asks(pg); takes(pg, "/تحت/.test(document.getElementById('km-text').value)", "an empty line opened here: the other's line comes")
        pg.keyboard.type("هنا"); ok(sorted(value(pg, "km-text").split("\n")) == sorted([*OLD.split("\n"), "هنا", "تحت"]), f"and the words go in a line of their own: {value(pg, 'km-text')!r}")
    with page(*LAPTOP, **kw) as pg:   # stored with empty lines at its end, and with spaces at its start
        start(pg, text="  - أول\nآخر\n\n"); cursor(pg, len("  - أول")); pg.keyboard.type("!"); other(pg, text="  - أول\nآخر سطر\n\n"); close(pg)
        ok(notes(pg)["k1"]["text"].rstrip() == "  - أول!\nآخر سطر", f"a stored empty end doubles nothing, a list keeps its indent: {notes(pg)['k1']['text']!r}")

    with page(*LAPTOP, **kw) as pg:   # the space stands inside the text by now: Enter came after it
        start(pg, text="حليب"); cursor(pg, 4); pg.keyboard.type(" "); pg.keyboard.press("Enter"); pg.keyboard.type("خبز "); other(pg, text="حليب وجبن"); close(pg)
        ok(notes(pg)["k1"]["text"] == "حليب وجبن\nخبز", f"a space before Enter does not double the line: {notes(pg)['k1']['text']!r}")
    with page(*LAPTOP, **kw) as pg:   # or the other device left it there
        start(pg, text="حليب"); cursor(pg, 4); pg.keyboard.type(" وجبن"); other(pg, text="حليب \nخبز"); close(pg)
        ok(notes(pg)["k1"]["text"] == "حليب وجبن\nخبز", f"nor does one that the other device left: {notes(pg)['k1']['text']!r}")
    with page(*LAPTOP, **kw) as pg:   # the next word after the space is not glued to the one before it
        start(pg); cursor(pg, len("سطر أول")); pg.keyboard.type(" "); other(pg, text=OLD + "\nتحت"); asks(pg); takes(pg, "/تحت/.test(document.getElementById('km-text').value)", "the other's line comes between two words")
        pg.keyboard.type("هنا"); ok(value(pg, "km-text") == OLD.replace("أول", "أول هنا") + "\nتحت", f"the space under the cursor stays: {value(pg, 'km-text')!r}")
    with page(*LAPTOP, **kw) as pg:   # an empty line opened here while the line above it changes there
        start(pg, text="حليب"); cursor(pg, 4); pg.keyboard.press("Enter"); other(pg, text="حليب وجبن"); asks(pg); takes(pg, "/وجبن/.test(document.getElementById('km-text').value)", "the line above the cursor changes")
        pg.keyboard.type("خبز"); ok(value(pg, "km-text") == "حليب وجبن\nخبز", f"the words go in their own line: {value(pg, 'km-text')!r}")
    with page(*LAPTOP, **kw) as pg:   # nothing is typed here
        start(pg, text="أول\n\n"); other(pg, text="أول\n\nثان"); asks(pg); takes(pg, "/ثان/.test(document.getElementById('km-text').value)", "a note that is only read takes the other's line")
        ok(value(pg, "km-text") == "أول\n\nثان", f"as it is, with no more empty lines: {value(pg, 'km-text')!r}")


def focus_stays(kw):
    with page(*LAPTOP, **kw) as pg:   # the item in use is removed on the other device
        start(pg, text="", items=ITEMS); pg.click('[data-kli="km|1"]'); other(pg, items=[ITEMS[0], ITEMS[2]]); asks(pg); takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===2", "an item goes on the other device")
        pg.keyboard.type("كلمة"); ok(pg.input_value('[data-klnew="km"]') == "كلمة", "what is typed next is not lost: it is in the box of a new item")
    with page(*LAPTOP, **kw) as pg:   # a label being typed
        start(pg, text="", items=ITEMS); pg.click('#kmodal [data-kmenu^="label|"]'); pg.keyboard.type("تصنيـ"); other(pg, title="عنوان جديد"); asks(pg); takes(pg, "document.querySelector('#km-title').value==='عنوان جديد'", "the title changes there while a label is typed here")
        pg.keyboard.type("ف"); ok(pg.input_value("#kmodal [data-labnew]") == "تصنيـف", f"the label goes on: {pg.input_value('#kmodal [data-labnew]')!r}"); pg.keyboard.press("Enter")
        takes(pg, "(notes.find(n=>n.id==='k1').labels||[]).includes('تصنيـف')", "and is added"); ok(pg.input_value("#kmodal [data-labnew]") == "", "its box is empty again")
    with page(*LAPTOP, **kw) as pg:   # a long list keeps its place
        many = [{"id": "m%d" % i, "t": "عنصر %d" % i, "done": False} for i in range(60)]
        start(pg, text="", items=many); pg.click('[data-kli="km|40"]'); y = pg.evaluate("document.querySelector('#kmodal .k-list').scrollTop"); other(pg, title="عنوان جديد"); asks(pg); takes(pg, "document.querySelector('#km-title').value==='عنوان جديد'", "a long list, changed there")
        z = pg.evaluate("document.querySelector('#kmodal .k-list').scrollTop"); ok(y > 0 and z == y, f"does not jump: {y} {z}")


def back_from_list(kw):
    """a text made a list and taken back: what was typed right before, right after, or on the other device meanwhile stays"""
    TO = "document.querySelector('#toast:not([hidden]) .toast-undo')"
    def turn(pg): pg.click('#kmodal [data-kmenu^="more|"]'); pg.click('[data-ktoggle="k1"]'); until(pg, TO); saved(pg)
    MD = "## خطة\n- أول\n- ثان"
    with page(*LAPTOP, **kw) as pg:
        start(pg, text=MD); cursor(pg, len(MD)); pg.keyboard.type(" وزيادة"); turn(pg); ok(rows(pg) == ["خطة", "أول", "ثان وزيادة"], f"the list: {rows(pg)}")
        pg.click('[data-klnew="km"]'); pg.keyboard.type("كلمة"); other(pg, items=[*notes(pg)["k1"]["items"], {"id": "x9", "t": "من هناك", "done": False}]); asks(pg); takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===4", "an item comes from the other device")
        pg.click("#toast .toast-undo"); takes(pg, "!!document.getElementById('km-text')", "back to a text"); saved(pg); t = notes(pg)["k1"]["text"]
        ok(t.startswith(MD + " وزيادة") and "من هناك" in t and "كلمة" in t and not notes(pg)["k1"]["items"], f"with its signs, and nothing typed is gone: {t!r}"); ok(value(pg, "km-text") == t, "the open note shows the same")
    with page(*LAPTOP, **kw) as pg:   # a list made a text and taken back
        start(pg, text="", items=[ITEMS[0], {**ITEMS[1], "done": True}]); turn(pg); cursor(pg, 0); pg.keyboard.type("شاي\n"); pg.click("#toast .toast-undo"); takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===3", "back to a list"); saved(pg)
        k = {x["t"]: x for x in notes(pg)["k1"]["items"]}; ok(set(k) == {"شاي", "لبن", "عيش"} and k["عيش"]["done"] and k["لبن"]["id"] == "i1" and notes(pg)["k1"]["text"] == "", f"with its ticks and the line typed since: {notes(pg)['k1']['items']}")
    with page(*LAPTOP, **kw) as pg:   # made a list on the other device, with signs in the text here
        start(pg, text=MD); cursor(pg, len(MD)); pg.keyboard.press("Enter"); pg.keyboard.type("هنا"); other(pg, text="", items=[{"id": "z%d" % i, "t": x, "done": False} for i, x in enumerate(["خطة", "أول", "ثان"])]); asks(pg)
        takes(pg, "document.querySelectorAll('#kmodal [data-kli]').length===4", "a list made there takes the line typed here"); ok(rows(pg) == ["خطة", "أول", "ثان", "هنا"], f"without its sign, nothing twice: {rows(pg)}")


def refused(kw):
    """a save that is not taken: the words stay in the window, and the next save sends them"""
    with page(*LAPTOP, **kw) as pg:
        start(pg); cursor(pg, 0); pg.keyboard.type("هنا "); pg.evaluate("async()=>{const c=notesCol;notesCol=null;await kSave();notesCol=c;render()}")
        ok(value(pg, "km-text") == "هنا " + OLD, f"the words stay: {value(pg, 'km-text')!r}"); other(pg, text=OLD + "\nتحت"); close(pg)
        ok(notes(pg)["k1"]["text"] == "هنا " + OLD + "\nتحت", f"and are saved the next time: {notes(pg)['k1']['text']!r}")
    with page(*LAPTOP, **kw) as pg:   # turning it into a list is not taken
        start(pg); cursor(pg, len(OLD)); pg.keyboard.type("\nكلام هنا"); pg.click('#kmodal [data-kmenu^="more|"]'); pg.evaluate("window._c=notesCol;notesCol=null"); pg.click('[data-ktoggle="k1"]'); pg.evaluate("()=>{notesCol=window._c;render()}")
        takes(pg, "document.getElementById('km-text')&&/كلام هنا/.test(document.getElementById('km-text').value)", "a text that could not be made a list keeps what was typed")


def deleted(kw):
    with page(*LAPTOP, **kw) as pg:
        start(pg); cursor(pg, 0); pg.keyboard.type("هنا "); write(pg, {k: v for k, v in notes(pg).items() if k != "k1"}); close(pg)
        ok("k1" not in notes(pg), "a note deleted on the other device is not made again from the changed words")


kw = {"build": SB_BUILD} if "ACCOUNT" in sys.argv else {}
for part in (both_sides, same_line, open_window, plain_box, composing, list_items, other_kind, both_kinds, spaces, focus_stays, back_from_list, refused, deleted):
    print("--", part.__name__)
    try: part(kw)
    except Exception as e: ok(False, f"{part.__name__} stopped: {str(e)[:300]}")
done()
