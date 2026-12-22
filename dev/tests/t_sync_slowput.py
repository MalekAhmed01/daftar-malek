import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done
# GitHub store: the 20 s timeout of a GitHub call also covers the upload of the request body.
# a big data file on a slow link must get more time, or it is aborted on every try (verifier follow-up to review 7.3).
HOLD = """([n])=>{window.ab=[];const f0=window.fetch;
  window.fetch=(u,o)=>new Promise((_,rej)=>o.signal.addEventListener('abort',()=>{ab.push(n);rej(new Error('abort'))}));
  ghFetch('https://api.github.com/x',{method:'PUT',body:'x'.repeat(n)}).catch(()=>{});window.fetch=f0}"""
with page() as pg:
    pg.wait_for_timeout(1500)
    pg.evaluate(HOLD, [2000])
    pg.clock.fast_forward(21000); pg.wait_for_timeout(100)
    ok(pg.evaluate("ab") == [2000], "a small PUT that hangs is still given up after 20 s")
    pg.evaluate(HOLD, [1400000])
    pg.clock.fast_forward(25000); pg.wait_for_timeout(100)
    ok(pg.evaluate("ab") == [], "a 1.4 MB upload is not cut off at 25 s")
    pg.clock.fast_forward(40000); pg.wait_for_timeout(100)
    ok(pg.evaluate("ab") == [1400000], "but it is given up in the end: " + str(pg.evaluate("ab")))
done()
