# 26 Dec, from our review of the watch page as pages (#243): going between its pages, and another device, lose no words and no place, and Back does what it says.
from watchmock import *

def words(pg):
    seed(pg); pg.evaluate("([a,b])=>Promise.all([[a,'كلام الأول'],[b,'كلام الثاني']].map(([i,t])=>db.collection('notes').doc('n'+i).set({title:'',text:t,createdAt:1})))", W[:2]); until(pg, "notes.length>1"); item(pg, 0); pg.click("#view [data-wv-next]"); until(pg, f"wvId==='{W[1]}'"); until(pg, "document.querySelector('#view .wv-box .cm-content')")
    pg.click("#view .wv-box .cm-content"); pg.keyboard.press("ControlOrMeta+End"); pg.keyboard.type(" وزيادة"); pg.go_back(); until(pg, f"wvId==='{W[0]}'"); pg.wait_for_timeout(400); ok(pg.input_value("#w-text") == "كلام الأول", "Back to the first one: its own notes are in the box: %r" % pg.input_value("#w-text"))
    pg.click("#view .wv-box .cm-content"); pg.keyboard.press("ControlOrMeta+End"); pg.keyboard.type("!"); pg.evaluate("wvLeave()"); ok(stored(pg, lambda: note(pg, 0) == "كلام الأول!") and note(pg, 1) == "كلام الثاني وزيادة", "and each note keeps its words: %r %r" % (note(pg, 0), note(pg, 1)))

def drawn_again(pg):
    seed(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view .wv-card')"); pg.evaluate("goView('today')"); pg.wait_for_timeout(200); pg.evaluate("goView('watch')"); pg.wait_for_timeout(300); ok(pg.locator("#view .wv .wv-card").count() > 0, "left and opened again, the page is there")

def early_place(pg):
    seed(pg, **{W[0]: {"pos": 300}}); let = held(pg); go(pg, "item/" + W[0]); pg.gh.sb.put(pg.gh.uid, "watch", W[0], {**rows(pg)[W[0]], "pos": 400}); pg.evaluate("db.load('watch')"); ok(until(pg, "wvTime===400"), "setup: a newer place came before YouTube's frame"); let(); f = player(pg); pg.wait_for_timeout(900)
    f.evaluate("say({playerState:1})"); f.evaluate("say({playerState:2})"); pg.wait_for_timeout(300); until(pg, "!db.busy()", 9000); ok(abs(pg.evaluate("wvTime") - 400) < 5 and abs(rows(pg)[W[0]]["pos"] - 400) < 5, "the player starts at the newer place, and the old one is not stored over it: %s %s" % (rows(pg)[W[0]]["pos"], f.evaluate("got")))

def full_screen(pg):
    seed(pg); item(pg, 0); pg.click("#view [data-wv-lay=full]"); until(pg, "document.body.classList.contains('wv-full')"); pg.click("#view [data-wv-next]"); until(pg, f"wvId==='{W[1]}'"); player(pg).evaluate("say({playerState:1,currentTime:7})"); n = len(loads)
    pg.click("#view [data-wv-unfull]"); pg.wait_for_timeout(500); ok(pg.evaluate("[wvId,document.body.classList.contains('wv-full'),location.hash]") == [W[1], False, "#/watch/item/" + W[1]] and len(loads) == n, "full, next, out: the video being watched goes on: %s" % pg.evaluate("[wvId,wvFull,location.hash]")); pg.go_back(); pg.wait_for_timeout(300); ok("/item/" not in hash_(pg), "one Back leaves it: " + hash_(pg))
    go(pg, ""); go(pg, "item/" + W[0]); pg.click("#view [data-wv-lay=full]"); until(pg, "wvFull"); pg.wait_for_timeout(200); pg.evaluate("()=>{wvUnfull();wvUnfull()}"); pg.wait_for_timeout(600); ok(hash_(pg) == "#/watch/item/" + W[0], "out twice at once is one step: " + hash_(pg))
    # full, reload, out, Back
    go(pg, ""); go(pg, "item/" + W[0]); pg.click("#view [data-wv-lay=full]"); until(pg, "wvFull"); pg.reload(); until(pg, "typeof wvFull!=='undefined'&&wvFull&&document.querySelector('#wv-root')", 9000); pg.click("#view [data-wv-unfull]"); pg.wait_for_timeout(500); ok(hash_(pg) == "#/watch/item/" + W[0], "setup: out after a reload"); pg.go_back(); pg.wait_for_timeout(300); ok(hash_(pg) == "#/watch", "one Back is enough after it: " + hash_(pg))
    # a task's window over the full screen
    pg.evaluate("db.collection('tasks').doc('t9').set({title:'مهمة',area:'work',pri:'blue',status:'open',createdAt:1})"); until(pg, "tasks.some(t=>t.id==='t9')"); go(pg, "item/" + W[0]); pg.click("#view [data-wv-lay=full]"); until(pg, "wvFull"); pg.evaluate("openEditor(tasks.find(t=>t.id==='t9'))"); pg.wait_for_timeout(200); pg.keyboard.press("Escape"); pg.wait_for_timeout(500); ok(pg.evaluate("document.querySelector('#overlay').hidden&&wvFull"), "Escape closes the task, not the full screen too"); pg.evaluate("wvUnfull()"); pg.wait_for_timeout(400)

def paused_list(pg):
    seed(pg, **{LID: {"kind": "list", "ref": PL, "ytId": V[0], "title": "قائمة", "list": "", "done": False, "pos": 0, "dur": 0, "addedAt": 5, "openedAt": 0}}); go(pg, "item/" + LID); f = player(pg); until(pg, "wvIds.length"); f.evaluate("say({playerState:1,playlistIndex:0,currentTime:50})"); f.evaluate("say({playerState:2})"); stored(pg, lambda: rows(pg)[LID].get("pos") == 50); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
    pg.gh.sb.put(pg.gh.uid, "watch", LID, {**rows(pg)[LID], "pos": 90, "idx": 1, "vid": V[1]}); pg.evaluate("db.load('watch')"); until(pg, "wvTime===90"); pg.wait_for_timeout(300); ok(frames(pg) == 1, "a paused list that went on elsewhere stays in the small player"); go(pg, "item/" + W[0]); ok(told(pg) == [] and pg.evaluate("wvPid") == W[0], "setup: another one"); pg.evaluate("goView('today')"); pg.wait_for_timeout(200); ok(frames(pg) == 0, "one that was never played does not follow")

def order(pg):
    seed(pg, c_a={"order": 2}, c_b={"kind": "shelf", "title": "ب", "order": 2, "addedAt": 2}, c_c={"kind": "shelf", "title": "ج", "order": 9, "addedAt": 3}); until(pg, "wvLists.length===3"); names = lambda: pg.evaluate("wvLists.map(l=>l.title).join()"); a = names(); pg.evaluate("wvListMove('c_b',-1)"); ok(until(pg, "wvLists[0].id==='c_b'"), "two lists with one number can still be moved: %s %s" % (a, names()))

def back(pg):
    seed(pg); go(pg, ""); pg.fill("#wv-q", "فيديو 1"); until(pg, "document.querySelectorAll('#view .wv-card').length===1"); pg.click("#view .wv-card [data-wv-open]"); until(pg, "wvId"); pg.go_back(); pg.wait_for_timeout(300); ok(pg.input_value("#wv-q") == "فيديو 1" and pg.locator("#view .wv-card").count() == 1, "Back to a search: it is still there"); pg.click("#view [data-wv-view=cols]"); pg.click("#view [data-wv-go='list/c_a']"); pg.wait_for_timeout(150); ok(pg.input_value("#wv-q") == "", "a press to another list starts without it")
    pg.click("#view [data-wv-tab=done]"); pg.click("#view .wv-card [data-wv-open]"); until(pg, "wvId"); pg.go_back(); pg.wait_for_timeout(300); ok(pg.locator("#view [data-wv-tab=done][aria-pressed=true]").count() == 1 and pg.locator("#view .wv-card").count() == 1, "and to the finished ones")
    pg.click("#view [data-wv-tab='']"); open_(pg, W[0]); until(pg, f"wvId==='{W[0]}'"); pg.click("#view [data-wv-done]"); until(pg, "!wvId"); pg.wait_for_timeout(400); ok(hash_(pg) == "#/watch/list/c_a", "finished: back in its list"); pg.go_back(); pg.wait_for_timeout(300); ok(hash_(pg) == "#/watch", "and the next Back goes on: " + hash_(pg))

def not_by_itself(pg):
    seed(pg, **{W[0]: {"pin": True}}); go(pg, ""); let = held(pg); pg.click("#view .wv-pin"); until(pg, "wvId"); pg.go_back(); pg.wait_for_timeout(200); let(); go(pg, "item/" + W[1]); pg.wait_for_timeout(900); ok("playVideo" not in told(pg), "a video opened after one that was asked to play, and left, does not start by itself: %s" % told(pg))

run(words, drawn_again, early_place, full_screen, paused_list, order, back, not_by_itself)
