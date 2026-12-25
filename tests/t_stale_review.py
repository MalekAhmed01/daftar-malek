# What the review of the patched daily documents found (#169); each case went wrong before its fix.
import json
from harness import *
T0="2000-01-01"
def put(pg,col,d): pg.gh.put_text(f"data/{col}.json",json.dumps(d,ensure_ascii=False),"other device")
with page(1280,900) as pg:
    pg.wait_for_timeout(500); T=pg.evaluate("today()"); Y=pg.evaluate("daysAgo(1)")
    # ---------- two patches of another tab, the second one first seen in the middle of a read
    got=pg.evaluate("""async day=>{const f=db.files.routine,w='tabA',op=(n,k,id)=>({t:'patch',id:day,k,patch:{d:{done:{[id]:true}},how:{done:'map'},empty:{d:day,done:{}},n:[w,n]}});
      clearTimeout(f.timer);f.inflight=true;db.pending.routine=[op(1,'k1','one')];ghKeepQueue(db.pending);
      const real=db.req.bind(db);db.req=async(...a)=>{const r=await real(...a);ghKeepQueue({routine:[op(1,'k1','one'),op(2,'k2','two')]});return r};
      await db.fetch('routine');db.req=real;f.inflight=false;return (db.files.routine.docs[day]||{}).done}""",T0)
    ok(got=={"one":True,"two":True},f"a patch found during a read does not push an older one out: {got}")
    until(pg,"!db.busy()",9000); pg.evaluate("db.flushSoon('routine',10)"); until(pg,"!db.busy()",9000)
    # ---------- the Obsidian file is read before the journal has loaded
    put(pg,"journal",{Y:{"d":Y,"text":"A\nB2\nC","at":4102444800000}})
    r=pg.evaluate("""async y=>{vault={name:'v'};vaultOk=true;vaultWrite=async()=>{};vaultRead=async p=>p.includes(y)?{text:'A\\nB\\nC',mod:1000}:null;
      journal={};jFile={};jFileSeen={};db.files.journal.docs={};db.files.journal.fresh=false;goView('journal');jDay=y;render();await new Promise(r=>setTimeout(r,200));
      const before=document.querySelector('#j-text').value;await db.fetch('journal');await new Promise(r=>setTimeout(r,300));return [before,document.querySelector('#j-text').value]}""",Y)
    ok(r[1]=="A\nB2\nC",f"an old Obsidian file read before the journal does not double the day: {r}")
    # ---------- leaving the page right after typing
    pg.evaluate("vaultOk=false"); pg.click("#j-text"); pg.keyboard.press("Control+End"); pg.keyboard.type(" آخر كلمة"); pg.evaluate("goView('today')"); pg.wait_for_timeout(900); until(pg,"!db.busy()",9000)
    ok("آخر كلمة" in pg.gh.load_json("journal")[Y]["text"],"typing just before leaving the journal is saved: "+repr(pg.gh.load_json("journal")[Y]["text"]))
    # ---------- patches that wait belong to their repo
    pg.gh.offline=True; pg.evaluate("toggleRoutine('ward')"); pg.wait_for_timeout(300)
    n=pg.evaluate("""()=>{const mine=JSON.stringify(ghQueue()),cfg=ghLoad('gh-cfg');ghSave('gh-cfg',{...cfg,repo:'someone/other'});ghSave('gh-pending',null);const other=JSON.stringify(ghQueue()||{});ghSave('gh-cfg',cfg);return [mine.includes('patch'),other.includes('patch'),JSON.stringify(ghQueue()).includes('patch')]}""")
    ok(n==[True,False,True],f"patches waiting for one repo are not sent to another, and are still there for their own: {n}"); pg.gh.offline=False; pg.evaluate("db.resume()"); until(pg,"!db.busy()",15000)
done()
