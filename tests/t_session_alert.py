# #36: the end of a session is told outside the page too, and the screen stays on while the timer runs. The browser's notifications and wake lock are stand-ins.
import re
from harness import *
FAKE="""(()=>{const st=window.__s={shown:[],asked:0,locks:0,on:0,ctor:true,answer:'granted',fail:false};
  class N{constructor(t,o){if(!st.ctor)throw new TypeError('Illegal constructor');st.shown.push(['page',t,o.body,o.tag])}close(){}}
  Object.defineProperty(N,'permission',{get:()=>localStorage.getItem('t-perm')||'default'});
  N.requestPermission=async()=>{st.asked++;localStorage.setItem('t-perm',st.answer);return st.answer};
  window.Notification=N;
  st.reg={active:{},scope:new URL('./',location.href).href,showNotification:async(t,o)=>{st.shown.push(['worker',t,o.body,o.tag]);st.tray.push({tag:o.tag,close(){st.tray=st.tray.filter(x=>x!==this)}})},getNotifications:async()=>st.tray};st.tray=[];st.useReg=false;
  if(navigator.serviceWorker)navigator.serviceWorker.getRegistration=async()=>st.useReg?st.reg:undefined;
  Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{request:async()=>{st.locks++;if(st.fail)throw new Error('no');st.on++;const l={released:false,addEventListener(){},release:async()=>{if(!l.released){l.released=true;st.on--}}};st.last=l;return l}}});
  st.away=false;st.hide=false;document.hasFocus=()=>!st.away;Object.defineProperty(document,'hidden',{get:()=>st.hide})})()"""
shown=lambda pg:pg.evaluate("__s.shown"); on=lambda pg:pg.evaluate("__s.on")
def past(pg): pg.evaluate("()=>{pomo.start-=pomo.len;savePomo();pomoTickNow()}")
def see(pg,hide): pg.evaluate("h=>{__s.hide=h;if(h&&__s.last&&!__s.last.released){__s.last.released=true;__s.on--}document.dispatchEvent(new Event('visibilitychange'))}",hide)
def work(build):
    print("==",build)
    with page(400,900,build=build,init=FAKE) as pg:
        pg.evaluate("write('t1',{title:'مهمة التركيز',area:'work',pri:'blue',status:'open',planDate:today(),kind:'',client:'',createdAt:1},true)"); pg.wait_for_timeout(400)
        pg.tab("focus"); ask=pg.locator("#view .sa-ask")
        ok(ask.count()==1 and pg.evaluate("__s.asked")==0,"the page offers the alert, and the browser is not asked by itself")
        pg.evaluate("startPomo('t1')"); ok(until(pg,"__s.on===1"),"a running session keeps the screen on"); ok(pg.evaluate("__s.asked")==0,"starting asks for nothing")
        pg.evaluate("__s.away=true"); past(pg); pg.wait_for_timeout(150); ok(shown(pg)==[],"with no permission nothing is shown, and nothing breaks")
        pg.evaluate("cancelPomo()"); pg.click("#view [data-saask]"); ok(until(pg,"__s.asked===1") and until(pg,"!document.querySelector('#view .sa-ask')"),"pressing it asks the browser once, and the line goes")
        # the end of a session
        pg.evaluate("startPomo('t1')"); past(pg); ok(until(pg,"__s.shown.length===1"),"the time is up while another window is used: a notification"); n=shown(pg)[0]
        ok("انتهت الجلسة" in n[1] and "مهمة التركيز" in n[2],"it says what ended: %s"%n); ok(until(pg,"__s.on===0"),"the screen may sleep when the time is up")
        pg.evaluate("pomoTickNow()"); pg.evaluate("pomoTickNow()"); pg.wait_for_timeout(100); ok(len(shown(pg))==1,"once")
        pg.evaluate("keepPomo()"); ok(until(pg,"__s.on===1"),"going on keeps it on again"); pg.evaluate("()=>{pomo.start-=3700000;pomoTickNow()}"); ok(until(pg,"__s.on===0"),"but not for hours of a timer that was forgotten")
        pg.evaluate("cancelPomo()")
        # a break, and where the page is looked at
        pg.evaluate("startIdleBreak()"); ok(until(pg,"__s.on===1"),"also in a break"); past(pg); ok(until(pg,"__s.shown.length===2") and "انتهت الاستراحة" in shown(pg)[1][1],"the end of a break: %s"%shown(pg)[1:])
        ok(shown(pg)[0][3]!=shown(pg)[1][3],"the second is not swallowed by the first")
        pg.evaluate("__s.away=false"); pg.evaluate("startPomo('t1')"); past(pg); pg.wait_for_timeout(150); ok(len(shown(pg))==2,"while the page is looked at there is no notification on top of it"); pg.evaluate("cancelPomo()")
        # Android: only the worker can show one
        pg.evaluate("()=>{__s.away=true;__s.ctor=false;__s.useReg=true}"); pg.evaluate("startPomo('')"); past(pg); ok(until(pg,"__s.shown.length===3") and shown(pg)[2][0]=="worker","on a phone the page's worker shows it: %s"%shown(pg)[2:]); pg.evaluate("cancelPomo()")
        pg.evaluate("()=>{meetings=[{id:'m9',title:'اجتماع',date:today(),time:(d=>String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0'))(new Date(Date.now()+600000))}];alerted=new Set();meetAlerts()}"); ok(until(pg,"__s.shown.length===4") and shown(pg)[3][0]=="worker","and a meeting's too: %s"%shown(pg)[3:])
        ok(pg.evaluate("__s.tray.length")==2,"setup: both are still in the phone's list"); pg.evaluate("__s.away=false"); see(pg,True); see(pg,False); ok(until(pg,"__s.tray.length===1") and "timer" not in pg.evaluate("__s.tray[0].tag"),"looking at the page again clears the timer's, not the meeting's")
        pg.evaluate("()=>{__s.away=true;__s.ctor=true;__s.reg.scope='https://malekahmed01.github.io/'}"); k=len(shown(pg)); pg.evaluate("startPomo('')"); past(pg); ok(until(pg,"__s.shown.length>%d"%k) and shown(pg)[-1][0]=="page","another copy's worker is not used: a press on it would open that copy"); pg.evaluate("()=>{cancelPomo();__s.reg.scope=new URL('./',location.href).href}")
        # one tab, left a moment before the end
        k=len(shown(pg)); pg.evaluate("()=>{__s.away=false;startPomo('t1');pomo.start=Date.now()-pomo.len+3000;savePomo();pomoTickNow();__s.away=true;dispatchEvent(new Event('blur'))}"); ok(until(pg,"__s.shown.length>%d"%k,6000),"leaving in the last seconds: it is still told"); pg.evaluate("cancelPomo()")
        # a second tab of the same notebook
        two=pg.context.new_page(); two.goto(pg.url); two.wait_for_timeout(900); pg.evaluate("startPomo('t1')"); ok(until(two,"!!pomo&&pomo.title==='مهمة التركيز'"),"a timer started in one tab runs in the other"); two.evaluate("__s.away=true;localStorage.setItem('t-perm','granted')")
        pg.evaluate("__s.away=false"); pg.evaluate("plusFive()"); ok(until(two,"pomo.len===pset.focus*60000+300000"),"more time in one is more time in both"); pg.evaluate("pausePomo()"); ok(until(two,"!!pomo.pausedAt&&__s.on===0"),"a pause too, and the other lets the screen sleep"); pg.evaluate("resumePomo()"); until(two,"!pomo.pausedAt")
        pg.evaluate("()=>{pomo.start=Date.now()-pomo.len-(pomo.pausedMs||0)+2500;savePomo();paintPomo()}"); ok(until(pg,"pomo.over",8000) and until(two,"pomo.over",8000),"setup: the time is up in both"); two.wait_for_timeout(600); ok(two.evaluate("__s.shown")==[],"somebody is looking at it in the first tab: the hidden one says nothing: %s"%two.evaluate("__s.shown"))
        # the sound: the tab that hears of the end from the other one makes it too, when it is the one that can
        pg.evaluate("()=>{cancelPomo();window.__b=0;const b=beep;beep=()=>{__b++;b()};audioCtx={state:'running',currentTime:0,destination:{},createOscillator:()=>({frequency:{},connect(){},start(){},stop(){}}),createGain:()=>({gain:{},connect(){}})};startPomo('t1')}"); until(two,"!!pomo")
        pg.evaluate("()=>{clearInterval(pomoTick);pomo.start-=pomo.len;savePomo()}"); ok(until(two,"pomo.over",8000) and until(pg,"pomo.over&&__b===1"),"the end is heard in the tab that has sound, also when the other one saw it first: %s"%pg.evaluate("__b"))
        pg.evaluate("()=>{cancelPomo();startIdleBreak();}"); until(two,"!!pomo&&pomo.kind==='break'"); pg.evaluate("()=>{clearInterval(pomoTick);pomo.start-=pomo.len;savePomo()}"); ok(until(two,"!pomo",8000) and until(pg,"!pomo&&__b===2"),"the end of a break too"); pg.evaluate("startPomo('t1')"); until(two,"!!pomo"); two.evaluate("pausePomo()"); until(pg,"!!pomo.pausedAt"); ok(pg.evaluate("__b")==2,"a pause makes no sound")
        pg.evaluate("cancelPomo()"); ok(until(two,"!pomo"),"cancelled in one is cancelled in both"); pg.evaluate("startPomo('t1')"); until(two,"!!pomo"); two.evaluate("()=>{window.__stop=e=>e.stopImmediatePropagation()}"); two.evaluate("()=>{pomo.start-=pomo.len+1000}"); pg.evaluate("cancelPomo()"); two.evaluate("pomo&&pomoTickNow()"); two.wait_for_timeout(300); ok(two.evaluate("__s.shown")==[] and pg.evaluate("localStorage.getItem(Object.keys(localStorage).find(k=>/(^|:)pomo$/.test(k))||'-')") is None,"and an old one does not bring it back"); two.close(); pg.evaluate("__s.away=true")
        # the lock follows the timer and the page
        pg.evaluate("startPomo('t1')"); until(pg,"__s.on===1"); pg.evaluate("pausePomo()"); ok(until(pg,"__s.on===0"),"paused: the screen may sleep"); pg.evaluate("resumePomo()"); ok(until(pg,"__s.on===1"),"going on: it stays on")
        see(pg,True); ok(on(pg)==0,"setup: the browser lets go of it when the page is hidden"); see(pg,False); ok(until(pg,"__s.on===1"),"shown again: it is asked for again")
        pg.evaluate("()=>{__s.fail=true;__s.last.released=true;__s.on=0;__s.locks=0;for(let i=0;i<20;i++)pomoTickNow()}"); pg.wait_for_timeout(200); ok(pg.evaluate("__s.locks")<=2,"a refusal (low battery) is not asked again every second: %s"%pg.evaluate("__s.locks")); pg.evaluate("()=>{__s.fail=false;cancelPomo()}")
        # Settings
        pg.tab("settings"); pg.evaluate("setGo('timer')"); ok(pg.is_checked("#ps-notify") and pg.is_checked("#ps-awake"),"both are on at first"); pg.evaluate("for(const i of ['ps-notify','ps-awake'])document.getElementById(i).click()"); ok(until(pg,"pset.notify===false&&pset.awake===false"),"and can be turned off")
        for _ in range(60):
            if (pg.gh.load_json("settings").get("pomo") or {}).get("notify") is False: break
            pg.wait_for_timeout(100)
        ok(pg.gh.load_json("settings")["pomo"].get("awake") is False,"stored with the timer's settings"); k=len(shown(pg)); pg.evaluate("startPomo('t1')"); past(pg); pg.wait_for_timeout(200); ok(len(shown(pg))==k and on(pg)==0,"off: no notification, and the screen sleeps as usual"); pg.evaluate("cancelPomo()")
        pg.evaluate("localStorage.setItem('t-perm','denied')"); pg.evaluate("()=>{pset.notify=true;goView('settings');setGo('timer')}"); ok("إعدادات المتصفح" in pg.inner_text("#view"),"blocked in the browser: Settings says where to allow it"); pg.tab("focus"); ok(pg.locator("#view .sa-ask").count()==0,"and the timer's page does not go on asking")
    with page(400,900,build=build,init=FAKE) as pg:
        pg.tab("focus"); pg.click("#view [data-sano]"); ok(pg.locator("#view .sa-ask").count()==0 and pg.evaluate("__s.asked")==0,"«no» is an answer"); pg.evaluate("location.reload()"); pg.wait_for_timeout(1200); pg.tab("focus"); ok(pg.locator("#view .sa-ask").count()==0,"also after a reload")
work("stage_full.html"); work(SB_BUILD)
with page(400,900,init="delete window.Notification;Object.defineProperty(navigator,'wakeLock',{value:undefined})") as pg:
    pg.tab("focus"); pg.evaluate("startPomo('')"); pg.evaluate("()=>{pomo.start-=pomo.len;savePomo();pomoTickNow()}"); pg.wait_for_timeout(200); ok(pg.evaluate("pomo.over") and pg.locator("#view .sa-ask").count()==0,"a browser that has neither: the timer works as before")
# a press on it brings the notebook back (src/pwa/sw.js)
with page(400,900) as pg:
    r=pg.evaluate("""async src=>{const on={},log=[];let open=[];const HOME='https://x.test/daftar/';
      const self={location:HOME+'sw.js',addEventListener:(k,f)=>on[k]=f,clients:{claim(){},matchAll:async()=>open,openWindow:async u=>log.push('open '+u)}};new Function('self','caches','fetch',src)(self,{},()=>{});
      const press=async()=>{let p;on.notificationclick({notification:{close:()=>log.push('closed')},waitUntil:x=>p=x});await p};
      open=[{url:HOME+'old/#/today',focus:async()=>log.push('wrong')},{url:HOME+'#/focus',focus:async()=>log.push('focus')}];await press();open=[];await press();return log}""",open("../src/pwa/sw.js",encoding="utf8").read())
    ok(r==["closed","focus","closed","open https://x.test/daftar/"],"a press closes it and shows this copy's page, or opens it: %s"%r)
done()
