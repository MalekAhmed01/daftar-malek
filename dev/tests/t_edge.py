from harness import *
import json, time
X='<img src=x onerror="window.__xss=1">'
with page(390,844,"dark") as pg:
    # XSS + long text everywhere
    long="فيديو "+"طويل جداً "*15
    pg.evaluate(f"""()=>{{write('tx1',{{title:{json.dumps(X+long)},area:'work',kind:'',pri:'red',client:{json.dumps(X+'عميل باسم طويل جداً جداً')},stage:'',due:'',notes:'',status:'open',planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null}},true);
      writeNote('nx1',{{text:{json.dumps(X)},area:'',review:false,resolved:false,by:'claude',d:today(),createdAt:Date.now()}},true);
      meetCol.doc('mx1').set({{title:{json.dumps(X)},date:nextDay(today()),time:'10:00',calId:'',createdAt:1}})}}""")
    pg.wait_for_timeout(300)
    for v in ["today","focus","all","clients","notes","week"]:
        pg.tab(v); ok(not pg.evaluate("document.documentElement.scrollWidth>innerWidth"),f"no sideways scroll with long text: {v}")
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(100); ok(not pg.evaluate("document.documentElement.scrollWidth>innerWidth"),"settings fits")
    ok(not pg.evaluate("window.__xss"),"no script injection from titles/notes/meetings/clients")
    # performance with many tasks
    t0=time.time()
    pg.evaluate("""()=>{const now=Date.now();for(let i=0;i<1500;i++){const done=i%2;tasks.push({id:'p'+i,title:'تاسك رقم '+i,area:['work','content','study','side','personal'][i%5],kind:'',pri:['red','blue','black'][i%3],client:i%5==0?'عميل '+(i%20):'',due:'',notes:'',status:done?'done':'open',planDate:i%7==0?today():'',createdAt:now-i*1000,doneAt:done?now-i*60000:null,doneDate:done?ymd(new Date(now-(i%30)*864e5)):null})}}""")
    times={}
    for v in ["today","all","clients","week","focus","notes"]:
        times[v]=pg.evaluate(f"()=>{{view='{v}';const a=performance.now();render();return Math.round(performance.now()-a)}}")
    print("render ms with 1500 extra tasks:",times)
    ok(max(times.values())<400,"every tab renders under 0.4s with 1500 tasks")
    ctx=pg.evaluate("aiContext().length"); print("AI context chars:",ctx); ok(ctx<20000,"assistant context stays small")
done()
with page(390,844) as pg:
    # empty notebook
    pg.evaluate("()=>{tasks=[];notes=[];meetings=[];sessions=[];clients=[];render()}")
    for v in ["today","focus","all","clients","notes","week"]:
        pg.tab(v); ok(len(pg.inner_text("#view"))>10,f"empty notebook renders: {v}")
done()
