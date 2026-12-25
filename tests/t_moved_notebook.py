# 26 Dec 2026 (#45, review of #204): after the move to an account the old notebook (data in GitHub) is to read only. data/moved.json is the mark.
from harness import *
import testclock
T = testclock.today().isoformat()
MARK = "data/moved.json"
def mark(pg): pg.gh.put_text(MARK, "{}")
def unmark(pg): pg.gh.files.pop(MARK); pg.gh.shas.pop(MARK)
def look(pg): pg.evaluate("()=>{db.looked=0;return db.poll()}")
def wait(pg, f, timeout=8000):
    for _ in range(timeout // 100):
        if f(): return True
        pg.wait_for_timeout(100)
    return False
def ready(pg): ok(until(pg, "loaded&&!!notesCol&&!!meetCol&&!db.busy()", 15000), "setup: open"); pg.gh.commits.clear()
def moved(pg): return until(pg, "db.moved&&!document.querySelector('#moved').hidden")
def quick(pg, t): pg.tab("today"); pg.fill("#qa-title", t); pg.press("#qa-title", "Enter")
def sent(pg): return wait(pg, lambda: pg.evaluate("!db.busy()"), 15000)
NOTE = "db.collection('notes').doc('n1').set({title:'نوت',text:'قديم',createdAt:1})"
TASK = "db.collection('tasks').doc('t1').set({title:'مهمة قديمة',area:'work',pri:'blue',status:'open',planDate:%s,createdAt:1})" % json.dumps(T)

def open_when_it_moves():
    with page(1280, 900) as pg:
        ready(pg); pg.evaluate(NOTE); pg.evaluate(TASK); sent(pg); n = pg.gh.count("GET", "/contents/data$"); quick(pg, "مهمة عادية"); sent(pg)
        ok("مهمة عادية" in pg.gh.files["data/tasks.json"] and pg.gh.count("GET", "/contents/data$") == n and pg.locator("#moved").is_hidden(), "no mark: it saves as before, with no question more, and there is no bar")
        # words typed a moment before the mark is seen are sent first
        pg.tab("notes"); pg.evaluate("kOpen('n1')"); pg.wait_for_selector("#km-text"); pg.fill("#km-text", "آخر كلام"); mark(pg); look(pg)
        ok(moved(pg) and sent(pg) and pg.gh.load_json("notes")["n1"]["text"] == "آخر كلام", "the mark is seen: what was just typed is sent first"); a = pg.locator("#moved a"); ok("للقراءة فقط" in pg.inner_text("#moved") and a.get_attribute("href") == "beta/", "a bar says it is to read only, with a link: " + pg.inner_text("#moved"))
        ok(pg.evaluate("document.querySelector('#km-text').readOnly"), "the box that was open takes no more words"); pg.keyboard.press("Escape"); pg.gh.commits.clear()
        # nothing is saved, on the screen or in GitHub, and it says so
        pg.tab("today"); pg.click("#qa-title"); pg.keyboard.type("مهمة جديدة"); ok(pg.input_value("#qa-title") == "" and "انتقل" in pg.inner_text("#toast"), "a box cannot be typed in, and it says why: " + pg.inner_text("#toast"))
        pg.evaluate("toast('x')"); pg.click('[data-toggle="t1"]'); pg.wait_for_timeout(400); ok("انتقل" in pg.inner_text("#toast") and pg.evaluate("tasks.find(t=>t.id==='t1').status") == "open", "finishing a task: not saved, it says so, and the task is still open on the screen: " + pg.inner_text("#toast"))
        pg.wait_for_timeout(1500); ok(pg.gh.commits == [] and pg.evaluate("!db.busy()"), "nothing went to GitHub and nothing waits: %s" % pg.gh.commits)
        # reading, searching and the shared clients go on
        pg.click("[data-search]"); pg.keyboard.type("قديمة"); ok(until(pg, "document.querySelector('#search-ov').innerText.includes('مهمة قديمة')"), "searching works"); pg.keyboard.press("Escape")
        pg.evaluate("()=>{const d=document.createElement('div');d.id='sh-x';d.innerHTML='<div id=\"sh\"><form><input id=\"shx\"></form></div><div id=\"ai-ov\"><textarea id=\"aix\"></textarea></div>';document.body.append(d);window.shSent=0;d.querySelector('form').addEventListener('submit',e=>{e.preventDefault();shSent++})}"); pg.focus("#shx"); pg.keyboard.type("كلام"); pg.keyboard.press("Enter"); pg.focus("#aix"); pg.keyboard.type("سؤال"); ok(pg.input_value("#shx") == "كلام" and pg.evaluate("shSent") == 1 and pg.input_value("#aix") == "سؤال", "the shared clients and the assistant take words, and their forms are sent"); pg.evaluate("document.querySelector('#sh-x').remove()")
        # with no network, and after a reload, it is still to read only
        pg.reload(); ok(moved(pg), "opened again: still to read only"); pg.gh.offline = True; pg.reload(); ok(moved(pg) and pg.evaluate("tasks.some(t=>t.id==='t1')"), "with no network too, and the notebook can be read"); pg.gh.offline = False
        unmark(pg); look(pg); ok(until(pg, "!db.moved&&document.querySelector('#moved').hidden"), "the mark is taken away: the bar goes"); quick(pg, "بعد الرجوع"); sent(pg); ok("بعد الرجوع" in pg.gh.files["data/tasks.json"], "and it saves again")

def late_edits():
    with page(420, 900) as pg:
        ready(pg); pg.evaluate(TASK); sent(pg)
        # a phone with no network on the day of the move
        pg.gh.offline = True; quick(pg, "كتبتها بلا شبكة"); until(pg, "tasks.some(t=>t.title==='كتبتها بلا شبكة')"); pg.evaluate("db.collection('tasks').doc('t1').update({title:'مهمة قديمة معدّلة'})"); pg.evaluate("db.looked=0"); mark(pg); pg.gh.offline = False; pg.evaluate("dispatchEvent(new Event('online'))")
        ok(sent(pg) and "كتبتها بلا شبكة" in pg.gh.files["data/tasks.json"], "back online: its edits still reach GitHub"); ok(moved(pg) and until(pg, "document.querySelector('#moved').innerText.includes('كتبتها بلا شبكة')") and "مهمة قديمة معدّلة" in pg.inner_text("#moved"), "and the bar names them, because the account may not have them: " + pg.inner_text("#moved"))
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "it fits a phone"); pg.reload(); ok(until(pg, "document.querySelector('#moved').innerText.includes('كتبتها بلا شبكة')"), "they stay after a reload")
        pg.click("[data-movedok]"); ok(until(pg, "!document.querySelector('#moved').innerText.includes('كتبتها')&&!document.querySelector('#moved').hidden"), "until they are ticked off"); pg.reload(); moved(pg); ok("كتبتها" not in pg.inner_text("#moved"), "for good")
    with page(420, 900) as pg:
        # saved in the minute before the mark was seen here
        ready(pg); pg.evaluate("db.look()"); mark(pg); quick(pg, "في آخر دقيقة"); sent(pg); ok("في آخر دقيقة" in pg.gh.files["data/tasks.json"] and not pg.evaluate("db.moved"), "setup: saved after the mark, before this page has seen it"); look(pg); ok(moved(pg) and "في آخر دقيقة" in pg.inner_text("#moved"), "it is named too")

def files_and_calendar():
    with page(1280, 900) as pg:
        calls = []; pg.context.route("https://script.google.com/**", lambda r: (calls.append(json.loads(r.request.post_data or "{}").get("action")), r.fulfill(status=200, body='{"ok":true,"id":"ev1"}', headers={"access-control-allow-origin": "*"})))
        ready(pg); pg.tab("files"); pg.set_input_files("#f-up2", {"name": "a.md", "mimeType": "text/markdown", "buffer": b"old"}); until(pg, "lib.length===1&&!fBusy"); sent(pg); pg.evaluate("fOpenLib(lib[0].id)"); pg.click("[data-fedit]"); pg.fill("#fv-text", "typed before")
        pg.evaluate("d=>{calCfg={url:'https://script.google.com/macros/s/A/exec',key:'k'};db.collection('meetings').doc('m1').set({title:'اجتماع',date:d,time:'23:30',calId:'ev1'})}", T); sent(pg); mark(pg); look(pg); ok(moved(pg), "moved"); path = pg.evaluate("lib[0].path")
        import base64; ok(sent(pg) and wait(pg, lambda: base64.b64decode(pg.gh.blobs[path]).decode() == "typed before"), "an open file with unsaved words is saved first"); pg.gh.commits.clear(); n = len(pg.gh.blobs)
        pg.evaluate("fClose();render()"); pg.wait_for_timeout(2300); pg.set_input_files("#f-up", {"name": "b.md", "mimeType": "text/markdown", "buffer": b"new"}); pg.wait_for_timeout(700); ok(len(pg.gh.blobs) == n and pg.evaluate("lib.length") == 1 and "انتقل" in pg.inner_text("#toast"), "a new file is not uploaded")
        pg.tab("today"); pg.click('[data-meetdel="m1"]'); pg.click('[data-meetdel="m1"]'); pg.wait_for_timeout(700); ok(calls == [] and pg.evaluate("meetings.some(m=>m.id==='m1')"), "a meeting deleted here stays, and so does its event in the calendar: %s" % calls)
        ok(pg.gh.commits == [], "nothing went to GitHub: %s" % pg.gh.commits)

def by_itself():
    """what the page writes on its own is not said and not tried again and again"""
    with page(420, 900) as pg:
        ready(pg); mark(pg); look(pg); moved(pg); pg.evaluate("()=>{window.said=[];const t=toast;toast=(m,...a)=>{said.push(m);t(m,...a)}}"); pg.wait_for_timeout(2100); pg.evaluate("db.collection('config').doc('eventlog').update({x:1}).catch(()=>{})"); c = len(pg.gh.calls); pg.clock.run_for(130000); pg.wait_for_timeout(500)
        sentc = [c for c in pg.gh.commits if c[0] != MARK]; ok(pg.evaluate("said") == [] and sentc == [], "nothing is said or sent: %s %s" % (pg.evaluate("said"), sentc)); ok(len(pg.gh.calls) - c < 12, "and GitHub is asked no more than before: %d" % (len(pg.gh.calls) - c))

def before_the_mark():
    """no mark: a list of files that fails must not hold a save back"""
    with page(420, 900) as pg:
        ready(pg); pg.gh.fail(502, "GET", "/contents/data$", times=None); pg.evaluate("db.looked=0"); quick(pg, "والقائمة لا تعمل"); ok(wait(pg, lambda: "والقائمة لا تعمل" in pg.gh.files["data/tasks.json"], 5000), "the list of files fails: the save still goes out")
        mark(pg); pg.evaluate("db.looked=0"); quick(pg, "بعد العلامة"); ok(wait(pg, lambda: "بعد العلامة" in pg.gh.files["data/tasks.json"], 5000), "setup: saved after the mark, while the list fails"); pg.gh.rules.clear(); look(pg); ok(moved(pg) and "بعد العلامة" in pg.inner_text("#moved"), "it is named when the list works again")
    with page(420, 900) as pg:
        # the list gets no answer at all
        ready(pg); pg.gh.fail(200, "GET", "/contents/data$", times=None, hang=True); pg.evaluate("db.looked=0"); quick(pg, "والقائمة لا ترد"); ok(wait(pg, lambda: "والقائمة لا ترد" in pg.gh.files["data/tasks.json"], 9000), "the list of files never answers: the save goes out after a moment"); quick(pg, "والتي بعدها"); ok(wait(pg, lambda: "والتي بعدها" in pg.gh.files["data/tasks.json"], 3500), "and the next one does not wait again")
    with page(420, 900) as pg:
        # written with no network, and back within a minute of the last try
        ready(pg); pg.evaluate("db.looked=0"); pg.gh.offline = True; pg.evaluate(TASK); wait(pg, lambda: pg.evaluate("Object.values(db.files).some(f=>f.why)")); mark(pg); pg.gh.offline = False; pg.evaluate("dispatchEvent(new Event('online'))"); ok(sent(pg) and moved(pg) and "مهمة قديمة" in pg.inner_text("#moved"), "back online: GitHub is asked first, so the edit is named")
    with page(420, 900) as pg:
        # GitHub asks to wait while the list is on its way
        ready(pg); pg.evaluate("()=>{const l=db.look.bind(db);db.look=()=>l().then(()=>{db.until=Date.now()+600000});db.looked=0}"); n = pg.gh.count("PUT", ""); pg.evaluate(TASK); pg.wait_for_timeout(2500); ok(pg.gh.count("PUT", "") == n and pg.evaluate("db.busy()"), "nothing is sent while GitHub asks to wait")

def slow_actions():
    """an action that ends long after the press that began it: a list of the phone, a drag, a file window"""
    with page(1280, 900) as pg:
        ready(pg); pg.evaluate(TASK); pg.evaluate("Promise.all([['p9',{title:'مشروع',long:true}],['s9',{title:'خطوة',parentId:'p9'}]].map(([i,d])=>db.collection('tasks').doc(i).set({area:'work',pri:'blue',status:'open',planDate:'',createdAt:1,...d})))"); sent(pg); mark(pg); look(pg); moved(pg)
        pg.evaluate("openEditor(tasks.find(t=>t.id==='t1'))"); ok(until(pg, "[...document.querySelectorAll('#f-proj option')].some(o=>o.value==='p9')"), "setup: the project can be chosen"); pg.click("#f-proj"); pg.wait_for_timeout(2300); pg.select_option("#f-proj", "p9"); pg.wait_for_timeout(500)
        ok("انتقل" in pg.inner_text("#toast") and not pg.evaluate("tasks.find(t=>t.id==='t1').parentId"), "chosen 2 seconds after the press: it says so, and the screen goes back: " + pg.inner_text("#toast")); pg.evaluate("closeEditor()")
        pg.wait_for_timeout(2300); pg.evaluate("write('t1',{title:'لن يُحفظ'})"); pg.wait_for_timeout(500); ok(pg.evaluate("tasks.find(t=>t.id==='t1').title") == "مهمة قديمة", "with no press at all the screen goes back too")

def forms_keep_their_words():
    """what cannot be saved is not said to be saved, and stays where it was typed"""
    with page(420, 900) as pg:
        ready(pg); pg.evaluate(TASK); pg.evaluate("db.collection('tasks').doc('b1').set({title:'كتاب',area:'study',pri:'blue',status:'open',planDate:'',createdAt:1,book:{total:10,page:1,notes:[]}})"); sent(pg)
        pg.evaluate("openEditor(null)"); pg.fill("#f-title", "مهمة لم تُحفظ"); mark(pg); look(pg); moved(pg); pg.click('#editor button[type="submit"]'); pg.wait_for_timeout(400)
        ok(pg.locator("#overlay").is_visible() and pg.input_value("#f-title") == "مهمة لم تُحفظ" and "انتقل" in pg.inner_text("#toast"), "a new task: the window stays open with its words"); pg.evaluate("closeEditor()"); unmark(pg); look(pg); until(pg, "!db.moved")
        pg.evaluate("capOpen()"); pg.fill("#cap-title", "اتصل غداً"); mark(pg); look(pg); moved(pg); pg.click('#cap button[type="submit"]'); pg.wait_for_timeout(400); ok(pg.input_value("#cap-title") == "اتصل غداً" and pg.locator("#cap-done").is_hidden(), "the add sheet: the words stay, and it does not say saved"); pg.evaluate("capClose()")
        ok(pg.evaluate("Promise.all([db.collection('notes').doc('x').set({text:'x'}).then(()=>true,()=>false),writeNote('x',{text:'x'},true),write('x',{title:'x'},true)])") == [False, False, False], "a refused edit is an error for the one who asked")
        pg.evaluate("()=>{aiMsgs=[{role:'ai',text:'',actions:[{type:'pri',id:'t1',pri:'red',on:true}]}];return aiApply(0)}"); pg.wait_for_timeout(300); ok(pg.evaluate("!aiMsgs[0].actions[0].applied"), "the assistant does not tick a suggestion it could not save")
        pg.evaluate("()=>{pomo={id:'t1',title:'مهمة قديمة',kind:'focus',start:Date.now()-60000*30,len:60000*25};return finishPomo()}"); ok("اتسجلت" not in pg.inner_text("#pomo") and "لم تُسجل" in pg.inner_text("#pomo"), "the timer does not say the session is saved: " + pg.inner_text("#pomo")[:80])

def last_words():
    with page(1280, 900) as pg:
        # a box that saves when it is left, a draft of a note kept on the device, a note on a page of a book
        ready(pg); pg.evaluate("Promise.all([db.collection('config').doc('money').set({on:true,charity:0}),db.collection('moneymonths').doc(today().slice(0,7)).set({m:today().slice(0,7),avail:0,exp:[{id:'e1',name:'إيجار',amount:100}],jobs:[]})])"); sent(pg)
        pg.evaluate("()=>{kc={open:true,title:'',text:'مسودة على الجهاز',list:false,items:[],color:'',pinned:false,area:''};lwKeep();kc={...kc,open:false};lwId=lwWas='';lwDone=false}"); ok(pg.evaluate("lwRead().kc.text") == "مسودة على الجهاز", "setup: a draft on the device"); pg.tab("money"); ok(until(pg, "!!document.querySelector('#mny-av')"), "setup: the money page"); pg.click("#mny-av"); pg.keyboard.type("750"); mark(pg); look(pg); ok(moved(pg) and sent(pg), "moved")
        ok([m.get("avail") for m in pg.gh.load_json("moneymonths").values()] == [750], "the box being typed in is saved: %s" % pg.gh.load_json("moneymonths")); ok(any(n.get("text") == "مسودة على الجهاز" for n in pg.gh.load_json("notes").values()) and pg.evaluate("lwRead()===null"), "and so is the note kept on the device")
    with page(1280, 900) as pg:
        # a file on its way up when the mark is seen
        ready(pg); held = []; pg.context.route("https://api.github.com/**/contents/files/**", lambda r: held.append(r) if r.request.method == "PUT" else r.fallback()); pg.tab("files"); pg.set_input_files("#f-up2", {"name": "a.md", "mimeType": "text/markdown", "buffer": b"up"}); wait(pg, lambda: held); mark(pg); look(pg); pg.wait_for_timeout(1500)
        for r in held: pg.gh.handle(r)
        ok(moved(pg) and sent(pg) and [f["name"] for f in pg.gh.load_json("files").values()] == ["a.md"] and "a.md" in pg.inner_text("#moved"), "a file on its way up is waited for, listed and named: %s" % pg.gh.load_json("files"))

def names_of_late_edits():
    with page(420, 900) as pg:
        ready(pg); pg.evaluate("""d=>{const s=(c,i,x)=>db.collection(c).doc(i).set(x);return Promise.all([s('meetings','m1',{title:'اجتماع المورد',date:d,time:'23:30',calId:''}),s('clients','c1',{name:'شركة المثال',createdAt:1}),s('deals','d1',{clientId:'c1',count:4,createdAt:1}),s('dealpays','p1',{dealId:'d1',amount:300,day:d,createdAt:1}),s('videos','v1',{title:'فيديو أول',createdAt:1})])}""", T); sent(pg); pg.gh.offline = True
        pg.evaluate("""d=>{const c=(c,i)=>db.collection(c).doc(i);c('meetings','m1').delete();c('dealpays','p1').delete();c('dealpays','p2').set({dealId:'d1',amount:750,day:d,createdAt:2});c('deals','d1').update({count:5});c('notes','k1').set({title:'',text:'',items:[{id:'i1',t:'حليب'}],createdAt:1});c('videoscripts','v1').set({blocks:[],at:1});c('config','goals').set({items:[]})}""", T)
        # a deletion that an older version put in the queue has no name yet
        pg.evaluate("()=>{for(const o of db.pending.meetings)delete o.n;db.savePending()}"); mark(pg); pg.gh.offline = False; pg.reload(); ok(moved(pg) and sent(pg) and until(pg, "document.querySelectorAll('#moved li').length>=7"), "setup: sent and listed"); l = [" ".join(x.split()) for x in pg.locator("#moved li").all_inner_texts()]
        for w in (["حذف", "اجتماع المورد"], ["حذف", "300"], ["دفعة", "شركة المثال", "750"], ["اتفاق", "شركة المثال"], ["حليب"], ["سكريبت", "فيديو أول"], ["الأهداف"]): ok(any(all(x in i for x in w) for i in l), "named: %s in %s" % (w, l))
        # hiding the list takes away only what was on it; another tab's names are drawn when they come
        pg.evaluate("()=>localStorage.setItem('test:gh-late',JSON.stringify([...JSON.parse(localStorage.getItem('test:gh-late')),{c:'tasks',id:'zz',t:'من تبويب آخر'}]))"); pg.click("[data-movedok]"); ok(until(pg, "document.querySelector('#moved').innerText.includes('من تبويب آخر')") and pg.locator("#moved li").count() == 1, "a name that came meanwhile stays")
        pg.evaluate("()=>{const v=JSON.stringify([{c:'tasks',id:'yy',t:'اسم وصل الآن'}]);localStorage.setItem('test:gh-late',v);dispatchEvent(new StorageEvent('storage',{key:'test:gh-late',newValue:v}))}"); ok(until(pg, "document.querySelector('#moved').innerText.includes('اسم وصل الآن')"), "another tab adds one: it is drawn")

def script_and_journal():
    with page(1280, 900) as pg:
        ready(pg); pg.evaluate("Promise.all([db.collection('videos').doc('v1').set({title:'فيديو',status:'idea',createdAt:1}),db.collection('videoscripts').doc('v1').set({blocks:[{id:'a',t:'p',x:'نص قديم'}],at:1})])"); sent(pg); pg.tab("content"); pg.evaluate("ctOpen('v1')"); ok(until(pg, "document.querySelector('#ct-blocks')?.contentEditable==='true'"), "setup: the script can be typed in")
        mark(pg); look(pg); ok(moved(pg) and pg.evaluate("document.querySelector('#ct-blocks').contentEditable") == "false", "the open script takes no more words"); pg.evaluate("ctClose()"); pg.evaluate("ctOpen('v1')"); until(pg, "!!document.querySelector('#ct-blocks')"); ok(pg.evaluate("document.querySelector('#ct-blocks').contentEditable") == "false" and "نص قديم" in pg.inner_text("#ct-blocks"), "nor when it is opened again, and it can be read")
        unmark(pg); look(pg); until(pg, "!db.moved"); ok(pg.evaluate("document.querySelector('#ct-blocks').contentEditable") == "true", "the mark is taken away: it can be typed in again"); pg.evaluate("ctClose()"); mark(pg); look(pg); moved(pg)
        pg.tab("journal"); ok(pg.locator("#j-text").count() == 1 and pg.locator("[data-jprompt]:visible").count() == 0, "the journal: no buttons that write for you")
        ok(pg.evaluate("async()=>{const d=today();vault={};vaultOk=true;vaultRead=async()=>null;window.wrote=0;vaultWrite=async()=>{wrote++;return 1};journal[d]={d,text:'x',at:1};jWait.add(d);delete jFileSeen[d];await jFileTurn(d);return wrote}") == 0, "and the day's Obsidian file is left to the new notebook")

def windows_can_be_closed():
    """nothing of the closed notebook asks for an answer or holds the reader, and what was refused is not left on the screen"""
    with page(420, 900) as pg:
        ready(pg); pg.evaluate("""d=>{const s=(c,i,x)=>db.collection(c).doc(i).set(x),back=n=>{const t=new Date(d);t.setDate(t.getDate()-n);return ymd(t)};return Promise.all([
          s('tasks','t1',{title:'مؤجلة',area:'work',pri:'blue',status:'open',planDate:back(6),createdAt:1}),s('tasks','b1',{title:'كتاب',area:'study',pri:'blue',status:'open',planDate:'',createdAt:1}),
          s('notes','n1',{title:'مشتريات',text:'',items:[{id:'i1',t:'خبز',done:false}],createdAt:2}),s('notes','n2',{title:'للقراءة',text:'سطر',createdAt:1}),
          s('config','app',{name:'x',welcomed:true,introDone:true,seenRelease:'2026-01-01'}),s('config','money',{on:true,charity:0}),s('config','eventlog',{since:back(20),reasons:EV_DEF,hardDays:{}})])}""", T); sent(pg)
        mark(pg); look(pg); moved(pg); pg.reload(); moved(pg); pg.wait_for_timeout(3500); ok(pg.evaluate("evActive()&&evCount(tasks.find(t=>t.id==='t1'))>=3"), "setup: a task put off three times"); ok(pg.locator("#ev-sheet").count() == 0 and pg.locator("#news").count() == 0 and pg.locator(".ds-bar").count() == 0, "opened again: no question about a task, no news, no reminder of the daily sheet"); pg.evaluate("evCheckSheet()"); ok(pg.locator("#ev-sheet").count() == 0, "nor later")
        pg.tab("notes"); pg.wait_for_timeout(2200); pg.evaluate("toast('x')"); pg.click('.kcard[data-nid="n2"]'); pg.wait_for_selector("#km-text"); pg.wait_for_timeout(300); ok(pg.inner_text("#toast") == "x", "opening a note to read it says nothing"); pg.click("[data-kmclose]"); ok(until(pg, "document.querySelector('#kmodal').hidden"), "and it closes")
        pg.evaluate("kOpen('n1')"); pg.click("#kmodal [data-klcb]"); pg.click("[data-kmclose]"); pg.wait_for_timeout(500); ok(pg.locator("#kmodal").is_hidden() and "انتقل" in pg.inner_text("#toast") and not pg.evaluate("notes.find(n=>n.id==='n1').items[0].done"), "a line is ticked: the note still closes, says why, and the tick is not kept")
        pg.evaluate("()=>{kc={open:true,title:'',text:'كلام باقٍ',list:false,items:[],color:'',pinned:false,area:''};render()}"); pg.evaluate("kcClose()"); pg.wait_for_timeout(400); ok(not pg.evaluate("kc.open") and "كلام باقٍ" in (pg.evaluate("(lwRead()||{kc:{}}).kc.text") or ""), "the note composer closes, and its words stay on the device"); pg.evaluate("()=>{kcOpen();return kcClose()}"); ok("كلام باقٍ" in (pg.evaluate("(lwRead()||{kc:{}}).kc.text") or ""), "and a new empty composer does not take their place")
        pg.tab("journal"); pg.wait_for_timeout(2200); pg.evaluate("toast('x')"); pg.dispatch_event("#j-text", "pointerdown"); pg.wait_for_timeout(200); ok(pg.inner_text("#toast") == "x", "a finger that scrolls the journal gets no message"); pg.click("#j-text"); ok("انتقل" in pg.inner_text("#toast"), "a tap does")
        pg.tab("settings"); ok(pg.evaluate("setDraft.routine.length===routineItems.length&&routineItems.length>0"), "setup: settings"); pg.evaluate("document.querySelector('[data-srtdel]').click()"); pg.wait_for_timeout(900); ok(pg.evaluate("setDraft.routine.length===routineItems.length"), "settings: what was deleted there comes back")
        pg.tab("money"); m = "today().slice(0,7)"; until(pg, "!!document.querySelector('[data-mnyadd=exp]')"); pg.click("[data-mnyadd=exp]"); pg.wait_for_timeout(500); ok(pg.evaluate("(mnyM[%s]||{exp:[]}).exp.length" % m) == 0 and pg.locator('[data-mf^="exp|"]').count() == 0, "a refused row of the money page does not stay on the screen")
        pg.tab("focus"); pg.evaluate("()=>{pomo={id:'t1',title:'مؤجلة',kind:'focus',start:Date.now()-60000*30,len:60000*25};return finishPomo()}"); ok("اتسجلت" not in pg.inner_text("#view") and "لم تُسجل" in pg.inner_text("#view"), "the focus page does not say the session is saved"); pg.evaluate("()=>{pomo=null;savePomo();paintPomo();render()}")
        pg.evaluate("openEditor(tasks.find(t=>t.id==='t1'))"); pg.wait_for_timeout(100); pg.evaluate("()=>{edPri='red';paintPri();edSave(true)}"); pg.wait_for_timeout(500); ok(pg.evaluate("[edPri,document.querySelector('#overlay').hidden]") == ["blue", False], "the open task window goes back to what is stored"); pg.evaluate("()=>{const i=document.querySelector('#ed-subin');i.readOnly=true;i.value='خطوة مكتوبة'}"); pg.press("#ed-subin", "Enter"); ok(pg.input_value("#ed-subin") == "خطوة مكتوبة", "a step typed before stays in its box")

def while_it_closes():
    with page(1280, 900) as pg:
        # changes of many documents, a box with a short wait, a list item not entered yet
        ready(pg); pg.evaluate("Promise.all([...Array(8).keys()].map(i=>db.collection('notes').doc('l'+i).set({title:'n'+i,text:'x',labels:['قديم'],createdAt:i+1})).concat(db.collection('config').doc('notelabels').set({list:['قديم']})))"); sent(pg)
        pg.evaluate("()=>{const i=document.createElement('input');i.id='tmp';i.addEventListener('change',()=>{kRenameLabel('قديم',i.value);setTimeout(()=>db.collection('config').doc('goals').set({items:[]}),350)});document.body.prepend(i)}"); pg.focus("#tmp"); pg.keyboard.type("جديد")
        pg.evaluate("()=>{kc={open:true,title:'قائمة',text:'',list:true,items:[{id:'a',t:'خبز',done:false}],color:'',pinned:false,area:''};document.body.insertAdjacentHTML('beforeend','<div id=\"kc\"><input data-klnew=\"kc\" value=\"حليب\"></div>')}"); mark(pg); look(pg); ok(moved(pg) and sent(pg), "moved"); n = pg.gh.load_json("notes")
        ok([x["labels"] for i, x in n.items() if i.startswith("l")] == [["جديد"]] * 8 and "goals" in pg.gh.load_json("config"), "a change of many notes, and one that waits a moment, are sent whole"); ok([[i["t"] for i in x["items"]] for x in n.values() if x.get("title") == "قائمة"] == [["خبز", "حليب"]], "a list item that was still being typed is in the note")
    with page(1280, 900) as pg:
        # words typed while a file is on its way; the mark taken away meanwhile; a file being deleted
        ready(pg); held = []; pg.context.route("https://api.github.com/**/contents/files/**", lambda r: held.append(r) if r.request.method != "GET" else r.fallback())
        def go(): [pg.gh.handle(r) for r in held]; held.clear()
        pg.tab("files"); pg.set_input_files("#f-up2", {"name": "a.md", "mimeType": "text/markdown", "buffer": b"up"}); wait(pg, lambda: held); mark(pg); look(pg); pg.wait_for_timeout(900); unmark(pg); look(pg); go(); sent(pg); pg.wait_for_timeout(1500); ok(not pg.evaluate("db.moved") and not pg.evaluate("localStorage.getItem('test:gh-moved')"), "the mark is taken away while it closes: the notebook stays open")
        pg.set_input_files("#f-up", {"name": "b.md", "mimeType": "text/markdown", "buffer": b"up"}); wait(pg, lambda: held); mark(pg); look(pg); pg.wait_for_timeout(900); pg.tab("journal"); pg.click("#j-text"); pg.keyboard.type("كتبت أثناء الرفع"); go(); ok(moved(pg) and sent(pg) and any("أثناء" in j.get("text", "") for j in pg.gh.load_json("journal").values()), "words typed while it closes are sent"); unmark(pg); look(pg); until(pg, "!db.moved")
        pg.evaluate("()=>{fDelete(lib[0].id)}"); wait(pg, lambda: held); mark(pg); look(pg); pg.wait_for_timeout(900); go(); moved(pg); sent(pg); ok(len(pg.gh.load_json("files")) == 1, "a file being deleted: its row goes too, or the copy to the account would stop on it")

    with page(1280, 900) as pg:
        # a slow file save, words in the journal meanwhile; an item of an open list note; a script with the cursor in it
        ready(pg); pg.evaluate("Promise.all([db.collection('notes').doc('k1').set({title:'قائمة',text:'',items:[{id:'a',t:'خبز',done:false}],createdAt:1}),db.collection('videos').doc('v1').set({title:'فيديو',status:'idea',createdAt:1}),db.collection('videoscripts').doc('v1').set({blocks:[{id:'a',t:'p',x:'نص'}],at:1})])"); pg.tab("files"); pg.set_input_files("#f-up2", {"name": "a.md", "mimeType": "text/markdown", "buffer": b"old"}); until(pg, "lib.length===1&&!fBusy"); sent(pg); pg.evaluate("fOpenLib(lib[0].id)"); pg.click("[data-fedit]"); pg.fill("#fv-text", "typed")
        held = []; pg.context.route("https://api.github.com/**/contents/files/**", lambda r: held.append(r) if r.request.method == "PUT" else r.fallback()); mark(pg); look(pg); wait(pg, lambda: held); pg.wait_for_timeout(1200); pg.tab("journal"); pg.click("#j-text"); pg.keyboard.type("أثناء حفظ الملف"); [pg.gh.handle(r) for r in held]
        ok(moved(pg) and sent(pg) and any("أثناء حفظ" in j.get("text", "") for j in pg.gh.load_json("journal").values()), "words typed while the last words are sent are taken too"); unmark(pg); look(pg); until(pg, "!db.moved")
        pg.tab("notes"); pg.evaluate("kOpen('k1')"); pg.fill('[data-klnew="km"]', "حليب"); mark(pg); look(pg); ok(moved(pg) and sent(pg) and [i["t"] for i in pg.gh.load_json("notes")["k1"]["items"]] == ["خبز", "حليب"] and pg.evaluate("[...document.querySelectorAll('#kmodal [data-kli]')].map(i=>i.value)") == ["خبز", "حليب"], "an item not entered yet: saved, and still in the window"); pg.evaluate("kClose()"); unmark(pg); look(pg); until(pg, "!db.moved")
        pg.tab("content"); pg.evaluate("ctOpen('v1')"); pg.click("#ct-blocks"); pg.keyboard.press("End"); pg.keyboard.type(" جديد"); mark(pg); look(pg); pg.keyboard.type("ضائع"); ok(moved(pg) and sent(pg) and "جديد" in json.dumps(pg.gh.load_json("videoscripts"), ensure_ascii=False) and pg.evaluate("document.activeElement.id") != "ct-blocks", "a script: its words are sent, and the cursor leaves it at once")

def new_and_other_notebooks():
    with page(420, 900) as pg:
        # a repo with no data folder yet: the list is 404, and the first save makes it
        ready(pg); pg.gh.fail(404, "GET", "/contents/data$", times=None); pg.evaluate("db.looked=0"); quick(pg, "أول مهمة"); ok(sent(pg) and "أول مهمة" in pg.gh.files["data/tasks.json"], "no list of files: it still saves"); pg.gh.rules.clear()
        mark(pg); look(pg); moved(pg); pg.evaluate("ghConnectView('')"); pg.wait_for_selector("#gh-token"); pg.click("#gh-token"); ok(not pg.evaluate("document.querySelector('#gh-token').readOnly"), "the connect screen can be typed in"); pg.on("dialog", lambda d: d.accept()); pg.click("#gh-forget"); pg.click("#gh-forget"); pg.wait_for_timeout(1500)
        ok(pg.evaluate("[localStorage.getItem('test:gh-moved'),localStorage.getItem('test:gh-late')]") == [None, None], "disconnected: neither the mark nor the names stay in the browser")
    with page(420, 900, build=SB_BUILD) as pg:
        until(pg, "loaded&&!db.busy()"); ok(pg.locator("#moved").is_hidden(), "an account has no such bar"); quick(pg, "مهمة في الحساب"); ok(wait(pg, lambda: "مهمة في الحساب" in json.dumps(pg.gh.load_json("tasks"), ensure_ascii=False)), "and saves")

PARTS = (open_when_it_moves, late_edits, files_and_calendar, by_itself, before_the_mark, slow_actions, new_and_other_notebooks)
WORDS = (forms_keep_their_words, last_words, names_of_late_edits, script_and_journal, windows_can_be_closed, while_it_closes)   # t_moved_words.py runs these
only = sys.argv[1:]
for f in WORDS if only == ["WORDS"] else PARTS + WORDS if only else PARTS:
    if only and only != ["WORDS"] and f.__name__ not in only: continue
    try: f()
    except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e)[:500]))
done()
