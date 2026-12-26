# 10 Dec: a task whose day passed without being done IS postponed, even with no «أجّل» press (counted + logged once as an auto event).
import sys
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
EVS="Object.values(db.files).filter(f=>f.name.startsWith('events-')).flatMap(f=>Object.values(f.docs))"
mk="{title:'%s',area:'study',kind:'',pri:'blue',client:'',stage:'',due:'%s',notes:'',status:'%s',planDate:'%s',createdAt:Date.now()-5*864e5,doneAt:null,doneDate:null}"
def put(pg,id,title,due="",plan="",st="open"):
    pg.evaluate("writeRaw('%s',%s,true)"%(id,(mk%(title,due,st,plan)).replace("'+","'+").replace("+'","+'")))
with page(1280,800,build=B) as pg:
    pg.wait_for_timeout(600)
    pg.evaluate("db.collection('config').doc('eventlog').set({since:evAdd(today(),-6),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})"); pg.wait_for_timeout(500)
    pg.evaluate("Promise.all(tasks.map(t=>writeRaw(t.id,{planDate:'',due:'',status:'done'})))"); pg.wait_for_timeout(300)
    d3="'+evAdd(today(),-3)+'"; d1="'+evAdd(today(),-1)+'"
    put(pg,"s_plan","planned 3d ago",plan=d3); put(pg,"s_due","due 3d ago no plan",due=d3)
    put(pg,"s_today","due today",due="'+today()+'"); put(pg,"s_done","done one",plan=d3,st="done"); put(pg,"s_one","planned yesterday",plan=d1)
    pg.wait_for_timeout(700)
    ok(pg.evaluate("evCount(tasks.find(t=>t.id==='s_plan'))")==3,"planned 3 days ago, never postponed -> counted 3")
    ok(pg.evaluate("evCount(tasks.find(t=>t.id==='s_due'))")==3,"due 3 days ago, no plan date -> counted 3")
    ok(pg.evaluate("evCount(tasks.find(t=>t.id==='s_today'))")==0,"due today is not yet late")
    ok(pg.evaluate("evCount(tasks.find(t=>t.id==='s_done'))")==0,"a done task is never counted")
    ok(pg.evaluate("evCount(tasks.find(t=>t.id==='s_one'))")==1,"planned yesterday -> 1")
    pg.evaluate("evAutoLog()"); pg.wait_for_timeout(900)
    ev=pg.evaluate(EVS+".filter(e=>e.auto)")
    by={}
    for e in ev: by.setdefault(e["task"],[]).append(e)
    ok(len(by.get("s_plan",[]))==3 and len(by.get("s_due",[]))==3 and len(by.get("s_one",[]))==1,"auto events: 3 + 3 + 1")
    ok("s_today" not in by and "s_done" not in by,"nothing logged for due-today or done")
    e0=sorted(by["s_plan"],key=lambda e:e["from"])
    ok(all(e["type"]=="rescheduled" and e["src"]=="auto" and e["wd"]==e["from"] for e in e0),"type rescheduled, src auto, wd = the missed day")
    ok([e["n"] for e in e0]==[1,2,3],"n runs 1,2,3")
    pg.evaluate("evAutoLog()"); pg.wait_for_timeout(700)
    ok(len(pg.evaluate(EVS+".filter(e=>e.auto)"))==len(ev),"running it again logs nothing new")
    # an explicit postpone afterwards does not double the counter
    # 3 silent days -> no decision screen (26 Dec, #77): the task waits in «تحتاج إلى موعد»
    pg.evaluate("try{dsClose()}catch(e){}"); pg.tab("today"); pg.wait_for_timeout(500)
    ok(pg.locator("#ev-sheet").count()==0 and pg.evaluate("needsDay(tasks.find(t=>t.id==='s_plan'))"),"3 silent days -> in the box, no decision screen")
    # given a day from there, the count starts again (the old days stay in the log)
    pg.evaluate("write('s_plan',{planDate:today()},false)"); pg.wait_for_timeout(700)
    ok(pg.evaluate("evCount(tasks.find(t=>t.id==='s_plan'))")==0,"moved to today from the box: counted from zero")
    # a hard (low-achievement) day is skipped in the count but still logged
    pg.evaluate("evCfg.hardDays={...evCfg.hardDays,[evAdd(today(),-2)]:true}")
    ok(pg.evaluate("evCount(tasks.find(t=>t.id==='s_one'))")==1 and pg.evaluate("evCount(tasks.find(t=>t.id==='s_due'))")==2,"hard day not counted")
done()
