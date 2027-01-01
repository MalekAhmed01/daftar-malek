# #36: the end of a session is told outside the page too, and the screen stays on while the timer runs. The browser's notifications and wake lock are stand-ins.
import re
from harness import *
FAKE="""(()=>{const st=window.__s={shown:[],asked:0,locks:0,on:0,ctor:true,answer:'granted',fail:false};
  class N{constructor(t,o){if(!st.ctor)throw new TypeError('Illegal constructor');st.shown.push(['page',t,o.body,o.tag])}close(){}}
  Object.defineProperty(N,'permission',{get:()=>localStorage.getItem('t-perm')||'default'});
  N.requestPermission=async()=>{st.asked++;localStorage.setItem('t-perm',st.answer);return st.answer};
  window.Notification=N;
  st.reg={active:{},showNotification:async(t,o)=>{st.shown.push(['worker',t,o.body,o.tag])}};st.useReg=false;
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
    pg.tab("focus"); pg.evaluate("startPomo('')"); pg.evaluate("()=>{pomo.start-=pomo.len;pomoTickNow()}"); pg.wait_for_timeout(200); ok(pg.evaluate("pomo.over") and pg.locator("#view .sa-ask").count()==0,"a browser that has neither: the timer works as before")
# a press on it brings the notebook back (src/pwa/sw.js)
with page(400,900) as pg:
    r=pg.evaluate("""async src=>{const on={},log=[];let open=[];const HOME='https://x.test/daftar/';
      const self={location:HOME+'sw.js',addEventListener:(k,f)=>on[k]=f,clients:{claim(){},matchAll:async()=>open,openWindow:async u=>log.push('open '+u)}};new Function('self','caches','fetch',src)(self,{},()=>{});
      const press=async()=>{let p;on.notificationclick({notification:{close:()=>log.push('closed')},waitUntil:x=>p=x});await p};
      open=[{url:HOME+'old/#/today',focus:async()=>log.push('wrong')},{url:HOME+'#/focus',focus:async()=>log.push('focus')}];await press();open=[];await press();return log}""",open("../src/pwa/sw.js",encoding="utf8").read())
    ok(r==["closed","focus","closed","open https://x.test/daftar/"],"a press closes it and shows this copy's page, or opens it: %s"%r)
done()
