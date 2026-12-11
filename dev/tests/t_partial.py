from harness import *
import datetime
# 19 Nov (F4): a meeting word with no time no longer forces a time. Without a time it becomes a normal task; with one it is a meeting.
with page(1000,800,"dark") as pg:
    pg.evaluate("()=>{window.open=()=>{}}")
    n0=len(pg.evaluate("tasks"))
    pg.fill("#qa-title","ميتنج محمد"); pg.wait_for_timeout(50)
    ok(pg.is_visible("#qa-meet") and pg.is_visible("#qm-time"),"no time typed: line shows with day + time pickers")
    ok("اختياري" in pg.inner_text("#qa-meet"),"the time is marked optional")
    pg.press("#qa-title","Enter"); pg.wait_for_timeout(600)
    t=[x for x in pg.evaluate("tasks") if x["title"]=="ميتنج محمد"]
    ok(pg.input_value("#qa-title")=="" and len(t)==1 and not pg.gh.load_json("meetings"),"Enter without time: added as a normal task, no meeting")
    # a day word sets the task's day; «!» makes it red
    pg.fill("#qa-title","انترفيو مع شركة بكره !"); pg.wait_for_timeout(50); pg.press("#qa-title","Enter"); pg.wait_for_timeout(600)
    tom=pg.evaluate("plusDays(1)")
    t=[x for x in pg.evaluate("tasks") if x["title"]=="انترفيو مع شركة"]
    ok(len(t)==1 and t[0]["planDate"]==tom and t[0]["pri"]=="red","day word + «!» work on a meeting-word task: "+str(t and (t[0]["planDate"],t[0]["pri"])))
    # picked time still saves a meeting
    pg.fill("#qa-title","ميتنج سارة"); pg.wait_for_timeout(50)
    pg.fill("#qm-time","23:58"); pg.dispatch_event("#qm-time","input"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(1500)
    ms=list(pg.gh.load_json("meetings").values()); ok(len(ms)==1 and ms[0]["time"]=="23:58" and ms[0]["title"]=="ميتنج سارة","picked time saves the meeting")
    ok(not [x for x in pg.evaluate("tasks") if x["title"]=="ميتنج سارة"] and "ميتنج سارة" in pg.inner_text(".meets"),"shows in الميتنجات, not a task")
    # typed time is still a meeting
    pg.fill("#qa-title","كول مع علي بكره الساعة 5"); pg.wait_for_timeout(50); pg.press("#qa-title","Enter"); pg.wait_for_timeout(1500)
    ms=[x for x in pg.gh.load_json("meetings").values() if x["title"]=="كول مع علي"]
    ok(len(ms)==1 and ms[0]["time"]=="17:00" and ms[0]["date"]==tom,"typed time: saved as a meeting "+str(ms))
    pg.fill("#qa-title","ميتنج محمد"); pg.wait_for_timeout(50); pg.screenshot(path=S+"/partial.png")
done()
