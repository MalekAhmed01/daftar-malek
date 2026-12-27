# 24 Dec: an edit made from a page that still holds an old copy must not drop what another device added:
# a routine or prayer tick, one cell of a money month, typing in a journal day. Each used to write the whole day or month.
# "another device" = a commit straight into the fake GitHub that this page has not read yet.
import base64,json,sys
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
PATCHES="gh-patches:malekahmed01/daftar-malek-data"   # the patches wait under their repo
IDLE="!db.busy()&&!jSaveT"   # nothing waits to be saved or sent

def other(pg,col,fn):
    d=pg.gh.load_json(col); fn(d); pg.gh.put_text(f"data/{col}.json",json.dumps(d,ensure_ascii=False,indent=1),"other device")
def idle(pg):
    pg.wait_for_timeout(120); until(pg,IDLE,8000)
def saved(pg):
    """this page's edit has reached GitHub"""
    pg.wait_for_timeout(900); ok(until(pg,IDLE,8000),"the edit was sent")

with page(1280,900,build=B) as pg:
    pg.wait_for_timeout(600)
    T=pg.evaluate("today()"); Y=pg.evaluate("daysAgo(1)"); M=T[:7]

    # ---------- routine: the «الروتين» strip on Today ----------
    pg.tab("today"); idle(pg)
    other(pg,"routine",lambda d:d.__setitem__(T,{"d":T,"done":{"sabah":True}}))
    pg.click('[data-rt="masaa"]'); saved(pg)
    got=pg.gh.load_json("routine")[T]["done"]
    ok(got.get("masaa") is True,"today: the tick made here is saved %s"%got)
    ok(got.get("sabah") is True,"today: the tick made on the other device is kept %s"%got)
    # untick here, after the other device ticked a third item
    other(pg,"routine",lambda d:d[T]["done"].__setitem__("ward",True))
    idle(pg)
    pg.evaluate("toggleRoutine('masaa')"); saved(pg)
    got=pg.gh.load_json("routine")[T]["done"]
    ok(not got.get("masaa"),"today: the untick is saved %s"%got)
    ok(got.get("ward") is True and got.get("sabah") is True,"today: an untick keeps the other device's ticks %s"%got)

    # ---------- routine: the habits grid, a past day ----------
    pg.evaluate("hbMonth='';goView('habits')"); idle(pg)
    other(pg,"routine",lambda d:d[Y]["done"].__setitem__("p_fajr",True))
    pg.evaluate("y=>hbToggle('masaa',y)",Y); saved(pg)
    got=pg.gh.load_json("routine")[Y]["done"]
    ok(got.get("masaa") is True and got.get("p_fajr") is True,"habits grid: both devices' ticks on yesterday %s"%got)

    # ---------- routine and prayers: the chips on the daily sheet ----------
    pg.tab("today"); idle(pg)
    other(pg,"config",lambda d:d.__setitem__("routine",{"items":[{"id":"ward","t":"الورد"},{"id":"masaa","t":"أذكار المساء"},{"id":"p_fajr","t":"الفجر"},{"id":"p_asr","t":"العصر"}]}))
    pg.reload(); pg.wait_for_timeout(900); idle(pg)
    pg.evaluate("t=>dsOpen(t)",T); pg.wait_for_selector("#dsheet [data-dsrout]"); pg.click("#dsheet [data-dsrout]")
    other(pg,"routine",lambda d:d[T]["done"].__setitem__("p_asr",True))
    pg.click('#dsheet [data-dsr="p_fajr"]'); saved(pg)
    got=pg.gh.load_json("routine")[T]["done"]
    ok(got.get("p_fajr") is True and got.get("p_asr") is True,"daily sheet: both devices' prayers %s"%got)
    pg.evaluate("dsClose()"); idle(pg)

    # ---------- money: one cell of a month ----------
    job=lambda i,n,price:{"id":i,"name":n,"client":"","price":price,"paid":0,"gave":False,"note":""}
    exp=lambda i,n,a:{"id":i,"name":n,"amount":a,"day":"","done":False,"note":""}
    other(pg,"config",lambda d:d.__setitem__("money",{"on":True,"charity":15}))
    pg.gh.put_text("data/moneymonths.json",json.dumps({M:{"m":M,"upd":1,"avail":1000,"jobs":[job("j1","أول",100),job("j2","تاني",200)],"exp":[exp("e1","نت",50)]}},ensure_ascii=False),"seed")
    pg.reload(); pg.wait_for_timeout(900); idle(pg)
    pg.evaluate("mnyMonth='';ldTab='sheets';goView('money')"); pg.wait_for_selector('[data-mf="job|j1|price"]')
    def laptop(d):
        m=d[M]; m["jobs"].append(job("j3","من اللابتوب",300)); m["jobs"][1]["paid"]=80; m["exp"].append(exp("e2","كهربا",70)); m["avail"]=2500; m["upd"]=2
    other(pg,"moneymonths",laptop)
    cell=lambda k,v:(pg.fill('[data-mf="%s"]'%k,str(v)),pg.dispatch_event('[data-mf="%s"]'%k,"change"))
    month=lambda:pg.gh.load_json("moneymonths")[M]
    ids=lambda k:[r["id"] for r in month()[k]]
    by=lambda k,i:next((r for r in month()[k] if r["id"]==i),{})
    cell("job|j1|price",150); saved(pg)
    ok(by("jobs","j1").get("price")==150,"money: the cell edited here is saved %s"%month())
    ok(ids("jobs")==["j1","j2","j3"],"money: the other device's new job is kept %s"%ids("jobs"))
    ok(by("jobs","j2").get("paid")==80,"money: the other device's cell in another row is kept %s"%by("jobs","j2"))
    ok(ids("exp")==["e1","e2"] and month()["avail"]==2500,"money: its new expense and «المتاح» are kept %s avail=%s"%(ids("exp"),month()["avail"]))
    ok(until(pg,"mnyDoc(today().slice(0,7)).exp.some(x=>x.id==='e2')"),"money: the other device's rows reach this page")
    pg.click('.mny-tabs [data-mnym="%s"]'%M)
    ok(pg.locator('[data-mf="exp|e2|name"]').count()==1 and pg.locator('[data-mf="job|j3|name"]').count()==1,"money: and show on the screen")
    # add a row / tick / delete from a stale copy
    other(pg,"moneymonths",lambda d:(d[M]["jobs"].append(job("j4","تاني من اللابتوب",400)),d[M].__setitem__("upd",d[M]["upd"]+1)))
    pg.click('[data-mnyadd="exp"]'); saved(pg)
    ok("j4" in ids("jobs") and len(ids("exp"))==3,"money: adding a row keeps the other device's row %s %s"%(ids("jobs"),ids("exp")))
    other(pg,"moneymonths",lambda d:(d[M]["exp"][0].__setitem__("note","من اللابتوب"),d[M].__setitem__("upd",d[M]["upd"]+1)))
    pg.check('[data-mf="exp|e1|done"]'); saved(pg)
    ok(by("exp","e1").get("done") is True and by("exp","e1").get("note")=="من اللابتوب","money: two cells of one row, one from each device %s"%by("exp","e1"))
    other(pg,"moneymonths",lambda d:(d[M]["jobs"].append(job("j5","تالت من اللابتوب",500)),d[M].__setitem__("upd",d[M]["upd"]+1)))
    pg.click('[data-mnydel="job|j1"]'); saved(pg)
    ok("j1" not in ids("jobs") and "j5" in ids("jobs") and "j3" in ids("jobs"),"money: a delete removes only its row %s"%ids("jobs"))
    pg.evaluate("document.querySelector('#toast button').click()"); saved(pg)
    ok(ids("jobs")[0]=="j1" and "j5" in ids("jobs"),"money: «رجوع» puts the row back in its place %s"%ids("jobs"))

    # ---------- money: clicks and keys straight after typing, as a person does it (the page must not redraw under them)
    focused=lambda:pg.evaluate("document.activeElement.dataset.mf||''")
    typed=lambda k,v:(pg.click('[data-mf="%s"]'%k),pg.keyboard.press("ControlOrMeta+a"),pg.keyboard.type(v))
    n=len(ids("exp")); typed("job|j5|price","510"); pg.click('[data-mnyadd="exp"]'); saved(pg)
    ok(len(ids("exp"))==n+1 and by("jobs","j5").get("price")==510,"money: the click right after typing still adds the row %s"%ids("exp"))
    typed("job|j5|paid","70"); pg.keyboard.press("Tab"); pg.wait_for_timeout(300)
    ok(focused()=="job|j5|gave","money: Tab moves on to the next cell %r"%focused())
    typed("job|j3|note","تم"); pg.click('[data-mf="job|j3|gave"]'); saved(pg)
    ok(by("jobs","j3").get("gave") is True and by("jobs","j3").get("note")=="تم" and by("jobs","j5").get("paid")==70,"money: then a checkbox %s"%by("jobs","j3"))

    # ---------- journal: typing in a day ----------
    other(pg,"journal",lambda d:d.__setitem__(T,{"d":T,"text":"سطر من امبارح بالليل","at":1}))
    pg.reload(); pg.wait_for_timeout(900); idle(pg)
    pg.evaluate("jDay='';goView('journal')"); pg.wait_for_selector("#j-text")
    jtext=lambda day=T:pg.gh.load_json("journal").get(day,{}).get("text","")
    def add_line(line,day=T):
        def f(d):
            x=d.get(day,{"d":day,"text":"","at":1}); x["text"]=(x["text"]+"\n"+line).lstrip("\n"); x["at"]=x["at"]+1; d[day]=x
        other(pg,"journal",f)
    def type_end(s):
        pg.click("#j-text"); pg.evaluate("(()=>{const t=document.getElementById('j-text');t.setSelectionRange(t.value.length,t.value.length)})()"); pg.keyboard.type(s)
    lines=lambda t:[l for l in t.split("\n") if l]
    add_line("من اللابتوب")
    type_end("\nمن الموبايل"); saved(pg)
    t=jtext()
    ok("من الموبايل" in t,"journal: what was typed here is saved %r"%t)
    ok("من اللابتوب" in t,"journal: the other device's line is kept %r"%t)
    # keep typing: nothing comes back twice, nothing is lost
    type_end(" وكمان"); saved(pg)
    t=jtext()
    ok(sorted(lines(t))==sorted(["سطر من امبارح بالليل","من اللابتوب","من الموبايل وكمان"]),"journal: typing on keeps every line once %r"%t)
    # the page reads the newer file while the box has the focus, then typing goes on
    add_line("سطر تاني من اللابتوب")
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(900)
    type_end(" خلاص"); saved(pg)
    t=jtext()
    ok("سطر تاني من اللابتوب" in t and "خلاص" in t,"journal: a line read while typing is kept %r"%t)
    ok(len(lines(t))==len(set(lines(t)))==4,"journal: still once each %r"%t)
    ok(until(pg,"document.getElementById('j-text').value===journal[jDay].text"),"journal: the box shows what is saved")
    pg.keyboard.type("!"); saved(pg)
    ok("خلاص!" in jtext(),"journal: the cursor stayed on the line being written %r"%jtext())
    # moving to another day with the box focused (Alt+arrow) must not carry this day's text into that one
    pg.click("#j-text"); pg.keyboard.press("Alt+ArrowRight"); idle(pg)
    ok(pg.evaluate("jDay")==Y and pg.input_value("#j-text")=="","journal: the day before opens with its own text %r"%pg.input_value("#j-text"))
    # a day this device does not have yet
    pg.evaluate("document.activeElement.blur()"); pg.evaluate("render()")
    add_line("أول سطر من اللابتوب",Y)
    type_end("أول سطر من الموبايل"); saved(pg)
    t=jtext(Y)
    ok(sorted(lines(t))==sorted(["أول سطر من اللابتوب","أول سطر من الموبايل"]),"journal: a new day written on both devices %r"%t)
    # ---------- journal: GitHub saved it, the answer never came (a phone that sleeps), several edits in one save
    L=pg.evaluate("daysAgo(2)"); net={"mode":""}
    def flaky(route):
        r=route.request
        if r.method!="PUT" or not net["mode"]: return route.fallback()
        if net["mode"]=="lost":
            b=json.loads(r.post_data); pg.gh.put_text("data/journal.json",base64.b64decode(b["content"]).decode(),b["message"])
        return route.abort()
    pg.route("**/contents/data/journal.json*",flaky)
    pg.evaluate("d=>jGo(d)",L); idle(pg); net["mode"]="down"
    pg.click("#j-text")
    for part in ["I"," went"," home"]: pg.keyboard.type(part); pg.wait_for_timeout(1100)
    q=lambda k:pg.evaluate("k=>(JSON.parse(localStorage.getItem('test:'+k)||'{}').journal||[]).length",k)
    ok(q("gh-pending")==0 and q(PATCHES)>=3,"the edits wait where a tab on an older version does not look: old queue %d, patches %d"%(q("gh-pending"),q(PATCHES)))
    net["mode"]="lost"; pg.evaluate("db.resume()"); pg.wait_for_timeout(1200)
    net["mode"]=""; pg.evaluate("db.resume()"); saved(pg)
    ok(jtext(L)=="I went home","journal: a save whose answer was lost is not applied twice %r"%jtext(L))
    ok(pg.evaluate("localStorage.getItem('test:gh-patches:malekahmed01/daftar-malek-data')") is None,"the sent edits are cleared from the queue")
    pg.unroute("**/contents/data/journal.json*")

    # ---------- journal: lines arrive above and below the cursor; the page reads them with nothing to save
    C=pg.evaluate("daysAgo(5)")
    other(pg,"journal",lambda d:d.__setitem__(C,{"d":C,"text":"one\ntwo\nthree","at":1}))
    poll=lambda:(pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"),pg.wait_for_timeout(900))
    poll(); pg.evaluate("document.activeElement.blur()"); pg.evaluate("d=>jGo(d)",C); idle(pg)
    pg.click("#j-text"); pg.evaluate("document.getElementById('j-text').setSelectionRange(6,6)")   # after «tw»
    other(pg,"journal",lambda d:d[C].update(text="one from the laptop\ntwo\nthree\nfour from the laptop",at=2)); poll()
    ok(pg.input_value("#j-text")=="one from the laptop\ntwo\nthree\nfour from the laptop","journal: the box shows them without a save %r"%pg.input_value("#j-text"))
    pg.keyboard.type("X"); saved(pg)
    ok(jtext(C)=="one from the laptop\ntwXo\nthree\nfour from the laptop","journal: the cursor stays on its line %r"%jtext(C))
    # while a word is being composed the box is left alone, then caught up
    ev=lambda n:pg.evaluate("n=>document.getElementById('j-text').dispatchEvent(new CompositionEvent(n,{bubbles:true}))",n)
    ev("compositionstart"); before=pg.input_value("#j-text")
    other(pg,"journal",lambda d:d[C].update(text=d[C]["text"]+"\nfive",at=3)); poll()
    ok(pg.input_value("#j-text")==before,"journal: not rewritten in the middle of a composed word %r"%pg.input_value("#j-text"))
    ev("compositionend")
    ok(pg.input_value("#j-text").endswith("\nfive"),"journal: caught up when the word is finished %r"%pg.input_value("#j-text"))

    # ---------- journal with an Obsidian folder whose file is newer than the stored day
    V=pg.evaluate("daysAgo(3)"); W=pg.evaluate("daysAgo(4)")
    other(pg,"journal",lambda d:d.__setitem__(V,{"d":V,"text":"stored line","at":1}))
    poll(); pg.evaluate("document.activeElement.blur()")
    pg.evaluate(r"""([v,w])=>{vault={name:'v'};vaultOk=true;jFileSeen={};vaultWrite=async()=>{};
      vaultRead=async p=>p.includes(v)?{text:'stored line\nfrom obsidian',mod:Date.now()}:p.includes(w)?{text:'only in obsidian',mod:Date.now()}:null}""",[V,W])
    day=lambda x:(pg.evaluate("document.activeElement.blur()"),pg.evaluate("d=>jGo(d)",x),pg.wait_for_timeout(300))
    day(V); ok(pg.input_value("#j-text")=="stored line\nfrom obsidian","journal: the newer file shows %r"%pg.input_value("#j-text"))
    other(pg,"journal",lambda d:d[V].update(text="from the phone\nstored line",at=4)); poll()
    day(W); day(V)
    ok(pg.input_value("#j-text")=="from the phone\nstored line\nfrom obsidian","journal: back on the day, the file and the phone's line are both there %r"%pg.input_value("#j-text"))
    type_end(" x"); saved(pg)
    ok(jtext(V)=="from the phone\nstored line\nfrom obsidian x","journal: and both are saved %r"%jtext(V))
    day(W); day(Y)
    ok(pg.locator('.jday[data-jday="%s"]'%W).count()==1,"journal: a day that is only in Obsidian is listed")

    # ---------- the merge itself
    tm=lambda was,ours,theirs:pg.evaluate("a=>textMerge(...a)",[was,ours,theirs])
    for name,was,ours,theirs,want in [
        ("different lines","a\nb\nc","A\nb\nc","a\nb\nC","A\nb\nC"),
        ("the same line on both: both kept","a\nb","a\nhere","a\nthere","a\nthere\nhere"),
        ("a line removed here stays removed","a\nb\nc","a\nc","a\nb\nc\nd","a\nc\nd"),
        ("removed there, edited here: the edit stays","a\nb","a\nb2","a","a\nb2"),
        ("the same new line on both: once","a","a\nsame","a\nsame","a\nsame"),
        ("typing on the last line while one is added after it","a\nmy li","a\nmy line","a\nmy li\nother","a\nmy line\nother"),
        ("both wrote on an empty page","","here","there","there\nhere")]:
        got=tm(was,ours,theirs); ok(got==want,"merge, %s: %r"%(name,got))
    twice=pg.evaluate("""()=>{const a=docPatchOp({text:'hel'},{text:{was:''}},{text:''}),b=docPatchOp({text:'hello world'},{text:{was:'hel'}},{text:''});
      const once=docPatch(docPatch(undefined,a),b);return [once.text,docPatch(docPatch(once,a),b).text]}""")
    ok(twice==["hello world","hello world"],"patches already in the document are skipped %s"%twice)
    rows=pg.evaluate("""()=>{const a=[{id:'1',v:1}],add=[{id:'2',v:2,_add:1}];
      return [rowsMerge(a,[{id:'gone',v:9}]),rowsMerge(rowsMerge(a,add),add),rowsMerge(a,[{id:'gone',_del:true}])]}""")
    ok(rows==[[{"id":"1","v":1}],[{"id":"1","v":1},{"id":"2","v":2}],[{"id":"1","v":1}]],"merge rows: an edit of a removed row is dropped, an add twice is one row %s"%rows)
# ---------- the demo keeps its data in the browser: its store patches too
with page(build="demo_full.html") as pg:
    got=pg.evaluate("""(async()=>{const r=db.collection('routine').doc('2000-01-01'),e={d:'2000-01-01',done:{}};
      await r.patch({done:{a:true}},{done:'map'},e);await r.patch({done:{b:true}},{done:'map'},e);return db.load('routine')['2000-01-01'].done})()""")
    ok(got=={"a":True,"b":True},"demo store: two ticks, both kept %s"%got)
done()
