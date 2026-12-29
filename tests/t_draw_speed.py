# #12: a redraw does not look through every task again for each task, and what it draws is the same.
from harness import *
SEED = open(S + "/draw_seed.js").read()
VIEWS = ["today", "all", "upcoming", "clients", "proj", "project:z0", "analytics", "focus", "team", "notes"]
# the plain way, as it was: what the page must still draw
PLAIN = """()=>{
  parentOf=t=>t&&t.parentId?tasks.find(p=>p.id===t.parentId)||null:null;
  subsOf=id=>tasks.filter(t=>t.parentId===id).sort((a,b)=>(a.createdAt||0)-(b.createdAt||0));
  focusOf=t=>{const ids=new Set([t.id]);if(!t.parentId)subsOf(t.id).forEach(s=>ids.add(s.id));return sessions.reduce((a,s)=>a+(ids.has(s.taskId)?(s.min||0):0),0)}
  drawing=f=>f()}"""   # with no maps every other question goes the plain way too
HTML = "v=>{goView(v);render();return document.querySelector('#view').innerHTML+document.querySelector('#side').innerHTML}"
LOOKS = """v=>{goView(v);let c=0;const own=[];
  for(const a of [tasks,sessions])for(const k of ['find','filter','some','reduce','forEach','map']){const f=Array.prototype[k];a[k]=function(...x){c++;return f.apply(this,x)};own.push([a,k])}
  render();own.forEach(([a,k])=>delete a[k]);return c}"""
with page(1280, 900) as pg:
    many = {}
    for n in (300, 1500):
        pg.evaluate(SEED, n)
        many[n] = {v: pg.evaluate(LOOKS, v) for v in VIEWS}
    for v in VIEWS:
        a, b = many[300][v], many[1500][v]
        # rows that are on the screen may still ask a question of their own; five times the tasks must not mean five times the looks
        ok(b < 150, f"{v}: {b} looks through the lists with 1500 tasks ({a} with 300)")
    pg.evaluate("goView('today')")
    n = pg.evaluate("()=>{let c=0;for(const k of ['find','some']){const f=Array.prototype[k];tasks[k]=function(...x){c++;return f.apply(this,x)}}dispatchEvent(new Event('resize'));paintShell();delete tasks.find;delete tasks.some;return c}")
    ok(n < 150, f"turning the phone: {n} looks through the list")
    fast = {v: pg.evaluate(HTML, v) for v in VIEWS}
    pg.evaluate(PLAIN)
    for v in VIEWS:
        ok(fast[v] == pg.evaluate(HTML, v) and len(fast[v]) > 500, f"{v}: the same page is drawn")
with page(1280, 900) as pg:
    pg.evaluate(SEED, 40)
    # nothing is remembered after a draw, and a list changed in the middle of one is read again
    ok(pg.evaluate("()=>{render();const n=subsOf('z0').length;tasks.push({id:'new',parentId:'z0',title:'x',status:'open'});return subsOf('z0').length===n+1&&parentOf({parentId:'new'}).id==='new'}"), "a task just added is seen at once")
    ok(pg.evaluate("()=>drawing(()=>{const n=subsOf('z0').length;tasks=[...tasks,{id:'n2',parentId:'z0',title:'x',status:'open'}];return subsOf('z0').length===n+1&&parentOf({parentId:'n2'}).id==='n2'})"), "also in the middle of a draw")
    ok(pg.evaluate("()=>drawing(()=>{subsOf('z0').length=0;return subsOf('z0').length>0})"), "a caller that changes its list does not change the next one's")
    ok(pg.evaluate("()=>{try{drawing(()=>{throw new Error('x')})}catch(_){}return drawIx===null}"), "a draw that fails leaves nothing behind")
    same = pg.evaluate("""()=>{const bad=[];for(let i=-800;i<20000;i+=7){const d=new Date(2020,0,1,i%24,i%60);d.setDate(d.getDate()+i);if(ymd(d)!==d.toLocaleDateString('en-CA'))bad.push(String(d))}
      if(ymd(new Date(NaN))!==new Date(NaN).toLocaleDateString('en-CA'))bad.push('invalid');return bad}""")
    ok(same == [], "the day of a date reads as before " + str(same[:3]))
done()
