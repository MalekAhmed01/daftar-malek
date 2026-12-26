# the notebook that keeps its data in GitHub, as the tests open it (stage_full.html, tests/harness.py): the "test" branch and storage names of its own.
# It was the published trial copy until 26 Dec 2026; that one is patch_trial.py now. This goes when /old/ goes.
import sys
src = open(sys.argv[1], encoding="utf8").read()
def rep(old, new, count=1):
    global src
    n = src.count(old)
    if n != count: sys.exit("%s: expected %d match(es), found %d: %s" % (__file__.rsplit("/", 1)[-1], count, n, old[:80]))
    src = src.replace(old, new)
n = src.count("localStorage.")
if n <= 10: sys.exit("%s: expected more than 10 localStorage. uses, found %d" % (__file__.rsplit("/", 1)[-1], n))
src = src.replace("localStorage.", "LS.")
rep('<script id="look">\n', '''<script id="look">
const LS=(()=>{const k=x=>x==="gh-cfg"?x:"test:"+x;return{getItem:x=>localStorage.getItem(k(x)),setItem:(x,v)=>localStorage.setItem(k(x),v),removeItem:x=>localStorage.removeItem(k(x))}})();
''')
rep("constructor(cfg){this.cfg=cfg;", 'constructor(cfg){this.cfg={...cfg,branch:"test"};')
rep('<meta name="apple-mobile-web-app-title" content="دفتر مالك">','<meta name="apple-mobile-web-app-title" content="دفتر تجربة"><meta name="apple-mobile-web-app-status-bar-style" content="default"><meta name="mobile-web-app-capable" content="yes">')
rep('<link rel="manifest" href="manifest.webmanifest">','<link rel="manifest" href="manifest.webmanifest"><meta name="apple-mobile-web-app-capable" content="yes">')
src = src.replace("%232747A0", "%23E07A1F").replace("%231B3478", "%23B35A10")
open(sys.argv[2], "w", encoding="utf8").write(src); print("ok")
