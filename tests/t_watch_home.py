# 27 Dec: a watch page that stays small at hundreds of videos: a first page of a fixed size, a list that is filtered, sorted and
# shown 20 at a time, and a choice between cards and two columns.
from watchmock import *

def vid(i): return "v%010d" % i
# 60 to watch in two lists (50 and 10), 3 to listen to in one, one of the 60 pinned
def many(pg):
    outside(pg)
    r = {"c_a": {"kind": "shelf", "title": "Long", "order": 1, "addedAt": 1}, "c_b": {"kind": "shelf", "title": "Short", "order": 2, "addedAt": 1},
         "c_h": {"kind": "shelf", "title": "Hear", "order": 3, "addedAt": 1, "listen": True}}
    for i in range(60):
        r["w" + vid(i)] = {"ytId": vid(i), "title": "n%02d" % i, "channel": "two" if i % 5 == 0 else "one", "list": "c_a" if i < 50 else "c_b",
                           "done": False, "pos": 100 if i in (7, 8) else 0, "dur": 0 if i == 49 else 100 + (i * 7) % 50, "addedAt": 1000 + i, "openedAt": 5000 + i if i in (7, 8) else 0}
    for i in range(60, 63):
        r["w" + vid(i)] = {"ytId": vid(i), "title": "h%02d" % i, "channel": "r", "list": "c_h", "done": False, "pos": 0, "dur": 600,
                           "addedAt": i, "openedAt": 9000 if i == 61 else 0}
    r["w" + vid(3)]["pin"] = True
    pg.evaluate("r=>Promise.all(Object.entries(r).map(([k,v])=>db.collection('watch').doc(k).set(v)))", r)
    until(pg, "watchList.length===63&&wvLists.length===3&&!db.busy()"); go(pg, "")

CARDS = "document.querySelectorAll('#view .wv-results .wv-card').length"
names = lambda pg: pg.evaluate("[...document.querySelectorAll('#view .wv-results .wv-card .wv-go b')].map(b=>b.textContent)")
shelves = lambda pg: pg.evaluate("[...document.querySelectorAll('#view .wv-results [data-wv-shelf]')].map(e=>e.dataset.wvShelf)")
pressed = lambda pg, sel: pg.get_attribute("#view " + sel, "aria-pressed") == "true"

def home(pg):
    many(pg)
    ok(shelves(pg) == ["pin", "c_h", "now", "new", "lists"], "the parts of the first page, pinned on top: %s" % shelves(pg))
    ok(pg.evaluate(CARDS) <= 8, "a few cards however many videos there are: %d" % pg.evaluate(CARDS))
    now = pg.evaluate("[...document.querySelectorAll('#view [data-wv-shelf=now] [data-wv-open]')].map(e=>e.dataset.wvOpen)")
    new = pg.evaluate("[...document.querySelectorAll('#view [data-wv-shelf=new] .wv-go b')].map(e=>e.textContent)")
    ok(now == ["w" + vid(8), "w" + vid(7)], "what was left half way: %s" % now)
    ok(new == ["n59", "n58", "n57", "n56"], "the newest, without what is listened to: %s" % new)
    tiles = pg.evaluate("[...document.querySelectorAll('#view [data-wv-shelf=lists] .wv-tabs [data-wv-go]')].map(b=>b.textContent)")
    ok(tiles == ["Long50", "Short10"], "a tile for each list to watch, with what is left: %s" % tiles)
    hear = "#view [data-wv-shelf=c_h]"
    ok(pg.locator(hear + " [data-wv-play]").count() == 1, "one card for a listening list")
    ok(pg.get_attribute(hear + " [data-wv-play]", "data-wv-open") == "w" + vid(61), "its button plays what was played last")
    pg.click(hear + " [data-wv-go='list/c_h']"); ok(until(pg, "location.hash==='#/watch/list/c_h'&&" + CARDS + "===3"), "its name opens the list")

def listed(pg):
    many(pg); go(pg, "list/c_a")
    ok(pg.evaluate(CARDS) == 20, "20 at first: %d" % pg.evaluate(CARDS))
    ok(pg.locator("#view .wv-tabs").count() == 0 and pg.locator("#view [data-wv-go='']").count() == 1, "in cards, a list has a way back instead of the row of lists")
    pg.click("#view [data-wv-showmore]"); ok(until(pg, CARDS + "===40"), "then 20 more")
    pg.click("#view [data-wv-showmore]"); ok(until(pg, CARDS + "===50") and pg.locator("#view [data-wv-showmore]").count() == 0, "until all are shown")
    pg.click("#view [data-wv-sort=old]"); ok(until(pg, CARDS + "===20") and names(pg)[0] == "n00" and pressed(pg, "[data-wv-sort=old]"), "oldest first, from the top again")
    pg.click("#view [data-wv-sort=short]"); ok(until(pg, "document.querySelector('#view .wv-results .wv-go b').textContent==='n00'") and names(pg)[1] == "n43", "shortest first: %s" % names(pg)[:3])
    pg.click("#view [data-wv-chan=two]"); ok(until(pg, CARDS + "===10") and all(int(n[1:]) % 5 == 0 for n in names(pg)), "one channel only: %s" % names(pg)[:3])
    open_(pg, "w" + vid(45)); pg.go_back()
    ok(until(pg, CARDS + "===10") and pressed(pg, "[data-wv-sort=short]") and pressed(pg, "[data-wv-chan=two]"), "Back keeps the order and the channel")
    pg.click("#view [data-wv-chan='']"); pg.click("#view [data-wv-sort=new]"); pg.click("#view [data-wv-showmore]"); until(pg, CARDS + "===40")
    open_(pg, "w" + vid(12)); pg.go_back(); ok(until(pg, CARDS + "===40"), "and how many were shown")
    go(pg, ""); go(pg, "list/c_a"); ok(pg.evaluate(CARDS) == 20 and pressed(pg, "[data-wv-sort=new]"), "opened afresh: the newest 20")
    go(pg, "list/c_b"); ok(pg.locator("#view [data-wv-showmore]").count() == 0, "no «more» for a short list")
    go(pg, ""); pg.fill("#wv-q", "n"); ok(until(pg, CARDS + "===20") and pg.locator("#view [data-wv-showmore]").count() == 1, "a search shows 20 at first too")

def columns(pg):
    many(pg)
    ok(pressed(pg, "[data-wv-view=cards]"), "cards unless chosen otherwise")
    pg.click("#view [data-wv-view=cols]")
    ok(until(pg, "document.querySelector('#view .wv-two .wv-tabs')"), "two columns")
    a, b = box(pg, "#view .wv-two .wv-lists"), box(pg, "#view .wv-two .wv-results")
    ok(apart(a, b) and abs(a["y"] - b["y"]) < 60, "the lists beside what is in them: %s %s" % (a, b))
    pg.click("#view .wv-tabs [data-wv-go='list/c_a']")
    ok(until(pg, CARDS + "===20") and pg.locator("#view .wv-tabs [data-wv-go='list/c_h']").count() == 1, "a list opens beside the lists, the listening ones too")
    pg.reload(); ok(until(pg, "document.querySelector('#view .wv-two')", 9000), "the choice is remembered on this device")
    go(pg, ""); pg.click("#view [data-wv-view=cards]"); ok(until(pg, "!document.querySelector('#view .wv-two')"), "and cards again")

def phone(w, h):
    with page(w, h, build=SB_BUILD) as pg: on_phone(pg)

def on_phone(pg):
    many(pg)
    flat = "document.documentElement.scrollWidth<=innerWidth"
    ok(pg.evaluate(flat), "the first page does not scroll sideways on a phone")
    go(pg, "list/c_a"); ok(pg.evaluate(flat), "nor does a list with its filters")
    go(pg, ""); pg.click("#view [data-wv-view=cols]"); until(pg, "document.querySelector('#view .wv-two')")
    a, b = box(pg, "#view .wv-two .wv-lists"), box(pg, "#view .wv-two .wv-results")
    ok(pg.evaluate(flat) and a["height"] < 70 and b["y"] >= a["y"] + a["height"] - 1, "in two columns the lists are one row above: %s" % a)

def played(pg):
    many(pg); go(pg, "list/c_h")
    pg.click("#view .wv-card [data-wv-open='w%s']" % vid(60)); go(pg, "")
    ok(until(pg, "document.querySelector('#view [data-wv-shelf=c_h] [data-wv-play]').dataset.wvOpen==='w%s'" % vid(60)), "the card plays what was played last, from the list too")

def traps(pg):
    many(pg); go(pg, "list/c_a")
    # an item with no channel: when one channel is left, the filter must not hide it with no way out
    pg.evaluate("wvCol().doc('w%s').update({channel:''})" % vid(1))
    pg.click("#view [data-wv-chan=two]"); until(pg, CARDS + "===10")
    pg.evaluate("Promise.all([0,1].map(i=>wvCol().doc('wv000000000'+i).update({title:'zz '+i})))")
    pg.fill("#wv-q", "zz"); ok(until(pg, CARDS + "===2"), "no hidden filter: %s" % names(pg))
    pg.fill("#wv-q", ""); pg.click("#view [data-wv-chan='']"); until(pg, CARDS + "===20")
    pg.click("#view [data-wv-showmore]"); until(pg, CARDS + "===40"); pg.fill("#wv-q", "n"); ok(until(pg, CARDS + "===20"), "typing starts from 20 again")
    pg.fill("#wv-q", ""); pg.click("#view [data-wv-showmore]"); until(pg, CARDS + "===40")
    pg.click("#view [data-wv-tab=done]"); pg.click("#view [data-wv-tab='']"); ok(until(pg, CARDS + "===20"), "so does the finished tab")
    pg.click("#view [data-wv-showmore]"); ok(until(pg, "document.activeElement===document.querySelectorAll('#view .wv-results .wv-go')[20]"), "after «more» the keyboard is on the first that came")
    pg.click("#view [data-wv-showmore]"); ok(until(pg, "document.activeElement===document.querySelectorAll('#view .wv-results .wv-go')[40]"), "the last time too")
    # «all lists» is a step back when the first page is the one before
    go(pg, ""); pg.click("#view .wv-tabs [data-wv-go='list/c_a']"); until(pg, "wvList==='c_a'"); n = pg.evaluate("history.length")
    pg.click("#view .wv-home"); ok(until(pg, "location.hash==='#/watch'"), "back to the first page")
    pg.go_forward(); ok(until(pg, "location.hash==='#/watch/list/c_a'"), "by a step back, so Forward returns: " + pg.evaluate("location.hash"))

def all_done(pg):
    many(pg)
    pg.evaluate("Promise.all(watchList.map(v=>wvCol().doc(v.id).update({done:true,pin:false,list:v.list==='c_h'?'c_a':v.list})).concat(wvCol().doc('c_h').delete()))")
    for view in ("cards", "cols"):
        pg.evaluate("k=>wvSetView(k)", view)
        ok(until(pg, "document.querySelector('#view .wv-results .wv-empty')"), view + ": nothing left to watch is said")

def narrow(w, h):
    with page(w, h, build=SB_BUILD) as pg:
        many(pg)
        for i in range(12): pg.evaluate("([i,c])=>wvCol().doc(i).update({channel:c})", ["w" + vid(i), "a channel number %d" % i])
        ok(pg.evaluate("document.querySelector('#view .wv-pin b').getBoundingClientRect().width") >= 150, "a pinned name has room")
        ok(pg.is_visible("#view [data-wv-shelf=lists] [data-wv-newlist] span"), "«new list» says what it is")
        go(pg, "list/c_a"); last = "#view [data-wv-chan='a channel number 0']"
        pg.locator(last).click(); pg.wait_for_timeout(200)
        ok(pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return r.left>=-1&&r.right<=innerWidth+1}", last), "the chosen channel stays in sight")
        pg.evaluate("Promise.all([...Array(8).keys()].map(i=>wvCol().doc('c_x'+i).set({kind:'shelf',title:'List number '+i,order:10+i,addedAt:1})))"); until(pg, "wvLists.length===11")
        go(pg, "list/c_x7"); pg.evaluate("wvSetView('cols')")
        ok(until(pg, "(()=>{const r=document.querySelector('#view .wv-tabs [aria-pressed=true]').getBoundingClientRect();return r.left>=-1&&r.right<=innerWidth+1})()"), "the open list is in sight after changing the view")

def neighbours(pg):
    """next and previous go as the list was shown"""
    many(pg); go(pg, "list/c_b"); pg.click("#view [data-wv-sort=old]"); pg.wait_for_timeout(150); n = names(pg); pg.locator("#view .wv-results .wv-card [data-wv-open]").first.click(); until(pg, "wvId"); title = lambda: pg.inner_text("#wv-root .wv-title")
    ok(title() == n[0] and pg.is_disabled("[data-wv-prev]") and pg.is_enabled("[data-wv-next]"), "the first one shown has no previous, and has a next: %s" % title()); pg.click("[data-wv-next]"); ok(until(pg, "document.querySelector('#wv-root .wv-title').textContent==='%s'" % n[1]), "next is the second one shown: %s %s" % (title(), n[:3]))
    # shortest first, and a length that is learnt while it plays
    pg.evaluate("Promise.all([['a',300],['b',0],['c',0]].map(([k,d],i)=>wvCol().doc('wzzzzzzzzzz'+k).set({ytId:'zzzzzzzzzz'+k,title:'z'+k,channel:'z',list:'c_z',done:false,pos:0,dur:d,addedAt:90-i,openedAt:0})).concat(wvCol().doc('c_z').set({kind:'shelf',title:'Z',order:9,addedAt:1})))"); until(pg, "wvLists.some(l=>l.id==='c_z')&&wvIn('c_z').length===3")
    go(pg, "list/c_z"); pg.click("#view [data-wv-sort=short]"); pg.wait_for_timeout(150); pg.locator("#view .wv-results [data-wv-open]").first.click(); until(pg, "wvId==='wzzzzzzzzzza'"); pg.click("[data-wv-next]"); until(pg, "wvId==='wzzzzzzzzzzb'"); pg.evaluate("wvCol().doc('wzzzzzzzzzzb').update({dur:100})"); pg.wait_for_timeout(250)
    ok(pg.get_attribute("[data-wv-next]", "data-to") == "wzzzzzzzzzzc", "next stays the next one shown: %s" % pg.get_attribute("[data-wv-next]", "data-to"))

run(home, neighbours, listed, columns, played, traps, all_done, (phone, (390, 844)), (narrow, (390, 844)))
