# «back» between the shared clients and one of them returns to the place on each page (#115)
from shared_world import *

def main(p):
    w = World(p)
    for i in range(30): w.client("عميل %d" % i)
    pg = w.open("nour", w=400, h=700); sees(pg, "عميل 0"); pg.wait_for_timeout(600)
    pg.evaluate("scrollTo(0,800)"); pg.wait_for_timeout(200); was = pg.evaluate("scrollY")
    ok(was > 500, "setup: a long list: %s" % was)
    pg.evaluate("document.querySelectorAll('#view [data-sh=\"open\"]')[20].click()"); pg.wait_for_timeout(600)
    ok(pg.evaluate("shClient!==''&&scrollY<50"), "setup: a client is open, from its top")
    pg.go_back(); pg.wait_for_timeout(800)
    ok(pg.evaluate("shClient===''") and abs(pg.evaluate("scrollY") - was) <= 2, "«back» returns to the place in the list: %s, was %s" % (pg.evaluate("scrollY"), was))
    w.end("shared_back")

with sync_playwright() as p: main(p)
print(len(fails), "failures")
