# 26 Dec, from the review of #242: the watch page and pictures lose nothing. A picture in the journal, a video's note restored from the bin, the place in the video,
# undo after a minute or a picture, the page standing still while a video plays, the keyboard, and a picture nobody uses any more.
from harness import *
from md_kit import *
import base64
YT = "M7lc1UVf-VE"; PNG = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEElEQVR4nGPwz44CIgYIBQAeEgRR3go1IgAAAABJRU5ErkJggg=="
DROP = """([sel,b64])=>{const bytes=Uint8Array.from(atob(b64),c=>c.charCodeAt(0)),dt=new DataTransfer();dt.items.add(new File([bytes],'a.png',{type:'image/png'}));document.querySelector(sel).dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}))}"""
FRAME = "<!doctype html><script>addEventListener('message',e=>{let m;try{m=JSON.parse(e.data)}catch(_){return}if(m.event==='say')parent.postMessage(JSON.stringify({event:'infoDelivery',info:m.info}),'*');if(m.func==='seekTo')parent.postMessage(JSON.stringify({event:'infoDelivery',info:{currentTime:m.args[0]+0.5,playerState:1}}),'*')})</script>"
def outside(pg):
    c = pg.context
    c.route("https://www.youtube.com/oembed**", lambda r: r.fulfill(status=200, headers={"access-control-allow-origin": "*"}, content_type="application/json", body='{"title":"محاضرة","author_name":"c"}'))
    c.route("https://i.ytimg.com/**", lambda r: r.fulfill(status=200, content_type="image/png", body=base64.b64decode(PNG))); c.route("https://www.youtube.com/embed**", lambda r: r.fulfill(status=200, content_type="text/html", body=FRAME))
def say(pg, t, s): pg.evaluate("([t,s])=>document.querySelector('#wv-player iframe').contentWindow.postMessage(JSON.stringify({event:'say',info:{currentTime:t,duration:3000,playerState:s}}),'*')", [t, s]); pg.wait_for_timeout(200)
def video(pg):
    outside(pg); pg.evaluate("goView('watch')"); pg.click("#view [data-wv-add]"); pg.fill("#wv-url", "https://youtu.be/" + YT); pg.press("#wv-url", "Enter"); pg.click("#view .wv-card [data-wv-open]"); ready(pg, "w-text"); pg.wait_for_timeout(300)
row = lambda pg, c: list(pg.gh.load_json(c).values())
saved = lambda pg: until(pg, "!db.busy()", 9000)
files = lambda pg: [k for k in (pg.gh.sb.files if hasattr(pg.gh, "sb") else pg.gh.blobs) if "files/pics/" in str(k)]

def journal_picture(pg):
    pg.tab("journal"); ready(pg, "j-text"); pg.click(ED("j-text")); pg.keyboard.type("صباح"); pg.evaluate(DROP, [ED("j-text"), PNG]); ok(until(pg, "document.getElementById('j-text').value.includes('](file:files/pics/')"), "setup: a picture in the journal")
    pg.wait_for_timeout(900); saved(pg); pg.wait_for_timeout(300); v = value(pg, "j-text"); ok("](file:files/pics/" in v and "[صورة]" not in v, "saved, the picture is still in the box: %r" % v); ok(v.strip() == row(pg, "journal")[0]["text"].strip(), "and it is what is stored")
    pg.evaluate("jGo(daysAgo(1))"); pg.evaluate("jGo(today())"); ready(pg, "j-text"); ok("](file:files/pics/" in value(pg, "j-text"), "the day opened again has it")
    pg.evaluate("()=>{const b=document.getElementById('j-text');b.focus();b.value='صباح';b.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.wait_for_timeout(900); saved(pg); pg.wait_for_timeout(300); ok(value(pg, "j-text").strip() == "صباح" == row(pg, "journal")[0]["text"].strip(), "its line can be deleted: %r" % value(pg, "j-text"))
    pg.evaluate("db.collection('journal').doc(daysAgo(3)).set({d:daysAgo(3),text:'كلمةنادرة ![](file:files/pics/abc.jpg)',at:1})"); until(pg, "!!journal[daysAgo(3)]"); ok("file:" not in pg.evaluate("JSON.stringify(searchHits('كلمةنادرة'))"), "search says that there is a picture, not its address")

def back_from_the_bin(pg):
    video(pg); pg.click(ED("w-text")); pg.keyboard.type("الأولى"); pg.keyboard.press("Enter"); pg.keyboard.press("Enter"); pg.keyboard.type("الثانية"); pg.evaluate("wvSave()"); saved(pg); nid = "nw" + YT; pg.evaluate("i=>db.collection('notes').doc(i).update({title:'عنواني',client:'شركة أ',labels:['مهم'],color:KC[1][0]})", nid); saved(pg)
    pg.evaluate("async i=>{await toTrash('note',notes.find(n=>n.id===i),[]);await notesCol.doc(i).delete()}", nid); until(pg, "trash.length===1&&!notes.some(n=>n.id==='%s')" % nid); pg.evaluate("wvGo('')"); pg.click("#view .wv-card [data-wv-open]"); ready(pg, "w-text"); pg.click(ED("w-text")); pg.keyboard.type("كلام أحدث"); pg.keyboard.press("Enter"); pg.keyboard.press("Enter"); pg.keyboard.type("وبعده"); pg.evaluate("wvSave()"); saved(pg); pg.evaluate("i=>db.collection('notes').doc(i).update({labels:['جديد'],resolved:true})", nid); saved(pg); pg.evaluate("wvGo('')")
    pg.evaluate("restoreTrash(trash[0].id)"); until(pg, "!trash.length"); saved(pg); n = pg.gh.load_json("notes")[nid]; t = n["text"]; ok(t == "الأولى\n\nالثانية\n\nكلام أحدث\n\nوبعده", "the deleted note comes back above the newer words, in order: %r" % t)
    ok((n["title"], n.get("client"), sorted(n["labels"]), bool(n.get("color")), n["resolved"]) == ("عنواني", "شركة أ", ["جديد", "مهم"], True, False), "with its title, client, colour and labels, and not in the archive: %s" % {k: n.get(k) for k in ("title", "client", "labels", "color", "resolved")})
    pg.evaluate("db.collection('notes').doc('l1').set({title:'قديمة',text:'أ',createdAt:1})"); until(pg, "notes.some(n=>n.id==='l1')"); pg.evaluate("async()=>{await toTrash('note',notes.find(n=>n.id==='l1'),[]);await notesCol.doc('l1').set({title:'جديدة',text:'',items:[{id:'i',t:'بند',done:false}],createdAt:2})}"); until(pg, "trash.length===1"); pg.evaluate("restoreTrash(trash[0].id)"); until(pg, "!trash.length"); saved(pg)
    n = row(pg, "notes"); ok(any(x.get("title") == "قديمة" and x["text"] == "أ" for x in n) and any(x.get("title") == "جديدة" and x.get("items") for x in n), "a list and a text are two notes")

def the_place(pg):
    video(pg); say(pg, 1200, 1); pg.evaluate("goView('today')"); pg.click("#wv-player [data-wv-shut]"); saved(pg); ok(row(pg, "watch")[0]["pos"] == 1200, "setup: watched to 20:00"); pg.evaluate("wvOpen('w%s')" % YT); ready(pg, "w-text"); pg.wait_for_timeout(300); say(pg, 0, 5); pg.click("#view [data-wv-stamp]"); ok("[20:00]" in value(pg, "w-text"), "back on the page, not played yet: the minute is still 20:00: %r" % value(pg, "w-text")); pg.evaluate("goView('today')"); saved(pg); ok(row(pg, "watch")[0]["pos"] == 1200, "and the place is kept: %s" % row(pg, "watch")[0]["pos"])

def undo(pg):
    video(pg); say(pg, 90, 1); K = pg.keyboard; pg.click(ED("w-text")); K.type("فكرة أولى"); pg.wait_for_timeout(700); K.press("Enter"); K.press("Control+ArrowLeft"); ok("[1:30]" in value(pg, "w-text"), "setup: a minute by the arrow"); K.press("ControlOrMeta+z"); ok("[1:30]" not in value(pg, "w-text") and "فكرة أولى" in value(pg, "w-text"), "undo takes the minute away, not the words: %r" % value(pg, "w-text"))
    pg.evaluate("()=>{const b=document.getElementById('w-text');b.focus();b.setSelectionRange(3,3)}"); pg.click("#view [data-wv-stamp]"); ok("فكرة أولى\n- [1:30]" in value(pg, "w-text"), "the button writes it under the line: %r" % value(pg, "w-text")); K.press("ControlOrMeta+z"); ok("[1:30]" not in value(pg, "w-text") and "فكرة أولى" in value(pg, "w-text"), "one undo for that too: %r" % value(pg, "w-text"))
    pg.evaluate(DROP, [ED("w-text"), PNG]); until(pg, "document.getElementById('w-text').value.includes('](file:')"); pg.click(ED("w-text")); K.press("ControlOrMeta+z"); ok("](file:" not in value(pg, "w-text") and "فكرة أولى" in value(pg, "w-text"), "and for a picture: %r" % value(pg, "w-text"))
    pg.evaluate("()=>{const b=document.getElementById('w-text');b.focus();b.value='\\nكلام';b.setSelectionRange(0,0)}"); K.press("Control+ArrowLeft"); v = value(pg, "w-text"); ok(v.startswith("- [1:30]") and v.endswith("\nكلام"), "on an empty first line it is written there: %r" % v)

def keyboard(pg):
    video(pg); say(pg, 90, 1); pg.focus("#view .wv-box .md-bar button"); pg.keyboard.press("ArrowLeft"); ok(value(pg, "w-text") == "" and pg.evaluate("[...document.querySelectorAll('#view .wv-box .md-bar button')].indexOf(document.activeElement)") == 1, "an arrow in the row of buttons goes to the next button: %r" % value(pg, "w-text"))
    pg.click(ED("w-text")); pg.keyboard.press("Control+ArrowLeft"); say(pg, 500, 1); pg.evaluate("()=>{window.opened=[];window.open=u=>{opened.push(u)};const b=document.getElementById('w-text');b.setSelectionRange(5,5)}"); pg.keyboard.press("Alt+Enter"); pg.wait_for_timeout(300); ok(pg.evaluate("opened") == [] and pg.evaluate("Math.floor(wvTime)") == 90, "Alt+Enter on a minute goes to it here: %s %s" % (pg.evaluate("opened"), pg.evaluate("wvTime")))
    pg.evaluate("()=>{const b=document.getElementById('w-text');b.value='https://example.com/x';b.setSelectionRange(5,5)}"); pg.keyboard.press("Alt+Enter"); ok(pg.evaluate("opened") == ["https://example.com/x"], "another link still opens")

def standing_still(pg):
    pg.set_viewport_size({"width": 390, "height": 700}); video(pg); say(pg, 10, 1); pg.evaluate("()=>{const b=document.getElementById('w-text');b.focus();b.value=Array.from({length:60},(_,i)=>'سطر '+i).join('\\n');b.setSelectionRange(b.value.length,b.value.length);b.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.keyboard.type("!"); pg.wait_for_timeout(300)
    pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(200); pg.evaluate("()=>{wvPosAt=0}"); say(pg, 60, 1); pg.wait_for_timeout(900); saved(pg); pg.wait_for_timeout(400); ok(row(pg, "watch")[0]["pos"] == 60 and pg.evaluate("scrollY") < 5, "the place is stored, and the page stays at the video: %s" % pg.evaluate("scrollY"))
    pg.evaluate("wvSave()"); saved(pg); pg.wait_for_timeout(500); ok(pg.evaluate("scrollY") < 5, "also when the notes are stored: %s" % pg.evaluate("scrollY")); ok(pg.evaluate("document.activeElement.closest('.wv-box')!==null"), "and the cursor is still in them"); pg.evaluate("document.activeElement.blur()"); pg.evaluate("scrollTo(0,0)"); pg.evaluate("p=>picPut(document.getElementById('w-text'),p)", "files/pics/abc.jpg"); pg.wait_for_timeout(300); ok(pg.evaluate("scrollY") < 5 and "abc.jpg" in value(pg, "w-text"), "a picture that finishes while the video is watched does not pull the page down: %s" % pg.evaluate("scrollY"))
    pg.evaluate("db.collection('watch').doc('w%s').update({title:'اسم جديد'})" % YT); ok(until(pg, "document.querySelector('.wv-title').textContent==='اسم جديد'"), "what changes is still shown")

def unused_picture(pg):
    pg.evaluate("Promise.all(['a','b'].map(i=>db.collection('notes').doc('p'+i).set({title:i,text:'',createdAt:1})))"); until(pg, "notes.some(n=>n.id==='pb')"); pg.tab("notes"); pg.evaluate("kOpen('pa')"); ready(pg, "km-text"); pg.evaluate(DROP, [ED("km-text"), PNG]); until(pg, "document.getElementById('km-text').value.includes('](file:')"); pg.evaluate("kClose()"); saved(pg)
    line = pg.gh.load_json("notes")["pa"]["text"]; path = line.split("(file:")[1].split(")")[0]; ok(len(files(pg)) == 1, "setup: one picture stored"); old = "()=>{const s=JSON.parse(LSX.getItem('pics')||'{}');for(const k in s.gone||{})s.gone[k]-=9*864e5;LSX.setItem('pics',JSON.stringify(s))}".replace("LSX", "(typeof LS!=='undefined'?LS:localStorage)")
    pg.evaluate("picSweep()"); pg.evaluate("t=>db.collection('notes').doc('pb').update({text:t})", line); pg.evaluate("db.collection('notes').doc('pa').update({text:''})"); saved(pg); pg.evaluate("picSweep()"); pg.evaluate(old); pg.evaluate("picSweep()"); ok(len(files(pg)) == 1, "taken out of one note, still in another: it stays")
    pg.evaluate("async()=>{await toTrash('note',notes.find(n=>n.id==='pb'),[]);await notesCol.doc('pb').delete()}"); until(pg, "trash.length===1"); saved(pg); pg.evaluate("picSweep()"); pg.evaluate(old); pg.evaluate("picSweep()"); ok(len(files(pg)) == 1, "its note is in the bin: it stays, the note can come back")
    pg.evaluate("trashCol.doc(trash[0].id).delete()"); until(pg, "!trash.length"); saved(pg); pg.evaluate("picSweep()"); ok(len(files(pg)) == 1, "nobody has it: it still waits some days, for an undo and for a draft on another device"); pg.evaluate(old)
    pg.evaluate("()=>{arrived.journal=false}"); pg.evaluate("picSweep()"); ok(len(files(pg)) == 1, "and never while the journal has not come"); pg.evaluate("()=>{arrived.journal=true}"); pg.evaluate("picSweep()"); pg.wait_for_timeout(300); ok(files(pg) == [], "then the file is deleted: %s" % files(pg))
    def put(i): pg.evaluate("i=>kOpen(i)", i); ready(pg, "km-text"); pg.evaluate("()=>{const b=document.getElementById('km-text');b.focus();b.value=''}"); pg.evaluate(DROP, [ED("km-text"), PNG]); until(pg, "document.getElementById('km-text').value.includes('](file:')"); return value(pg, "km-text")
    # put in and taken out before any sweep; the device's clock is not to be trusted
    pg.evaluate("db.collection('notes').doc('pc').set({title:'c',text:'',createdAt:1})"); until(pg, "notes.some(n=>n.id==='pc')"); put("pc"); pg.keyboard.press("ControlOrMeta+z"); pg.evaluate("kClose()"); saved(pg); pg.evaluate("picSweep()"); pg.evaluate(old)
    pg.evaluate("()=>{window.realSite=siteNow;siteNow=async()=>null}"); pg.evaluate("picSweep()"); ok(len(files(pg)) == 1, "no answer from the site about the time: nothing is deleted"); pg.evaluate("()=>{siteNow=realSite}"); pg.evaluate("picSweep()"); pg.wait_for_timeout(300); ok(files(pg) == [], "a wrong picture that was taken out at once goes too: %s" % files(pg))
    # still wanted somewhere the page can see
    for where, js in (("a task", "t=>db.collection('tasks').doc('tp').set({title:'x',area:'work',pri:'blue',status:'open',planDate:'',createdAt:1,notes:t})"), ("a library page that is open", "t=>{fOpen={src:'lib',id:'z',name:'a.md',type:'md',text:t}}"), ("a day shown from Obsidian", "t=>{jFile[daysAgo(9)]={text:t,was:'',file:t}}"), ("a library page that was open before", "t=>{notesMode='files';view='notes';fOpen=null;const i=document.createElement('div');i.innerHTML=mdToHtml(t);document.body.append(i);setTimeout(()=>{i.remove();notesMode='notes';render()},200)}")):
        pg.evaluate("()=>{notesMode='notes';goView('notes')}"); line = put("pc"); pg.evaluate("kClose()"); saved(pg); pg.evaluate("picSweep()"); pg.evaluate(js, line); pg.wait_for_timeout(350); pg.evaluate("db.collection('notes').doc('pc').update({text:''})"); saved(pg); pg.evaluate("picSweep()"); pg.evaluate(old); pg.evaluate("picSweep()"); pg.wait_for_timeout(200); ok(len(files(pg)) == 1, "%s has it: it stays" % where)
        pg.evaluate("p=>{delete jFile[daysAgo(9)];fOpen=null;return blobDel(p,blobShas.get(p)).catch(()=>{})}", line.split("(file:")[1].split(")")[0]); pg.evaluate("(typeof LS!=='undefined'?LS:localStorage).removeItem('pics')"); pg.evaluate("db.collection('tasks').doc('tp').delete()"); saved(pg)

# the GitHub store; t_watch_keeps_supabase.py runs it on an account. A name of a part runs only that one
build = SB_BUILD if SB_BUILD in sys.argv else None; only = [a for a in sys.argv[1:] if a != SB_BUILD]
# what is only on the page is the same with both stores
for f in (journal_picture, back_from_the_bin, the_place, unused_picture) + ((undo, keyboard, standing_still) if build else ()):
    if only and f.__name__ not in only: continue
    try:
        with page(1280, 850, **({"build": build} if build else {})) as pg: until(pg, "loaded&&!!notesCol&&!!trashCol&&!db.busy()", 15000); f(pg)
    except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e)[:260]))
done()
