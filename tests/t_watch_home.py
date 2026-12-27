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
                           "done": False, "pos": 100 if i in (7, 8) else 0, "dur": 600 - i, "addedAt": 1000 + i, "openedAt": 5000 + i if i in (7, 8) else 0}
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
    pg.click("#view [data-wv-sort=short]"); ok(until(pg, "document.querySelector('#view .wv-results .wv-go b').textContent==='n49'"), "shortest first")
    pg.click("#view [data-wv-chan=two]"); ok(until(pg, CARDS + "===10") and names(pg)[:2] == ["n45", "n40"], "one channel only: %s" % names(pg)[:3])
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

run(home, listed, columns, (phone, (390, 844)))
