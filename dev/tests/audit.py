# Full audit: every page × screen size × theme. Phones are real touch devices (no hover).
# Reports: script errors, sideways scroll, tap targets under 40px (touch) / 24px (mouse), text under 12px,
# content hidden under the phone tab bar, low contrast text, and errors from pressing every button on the page.
# python3 audit.py [--quick]   → writes audit.json next to it and prints a summary
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import json, glob, os, sys, contextlib
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
S=os.path.dirname(os.path.abspath(__file__))
SITE="https://malekahmed01.github.io/daftar-malek/test/"
QUICK="--quick" in sys.argv
SIZES=[(320,640,True),(375,812,True),(414,896,True),(768,1024,True),(1024,768,False),(1366,800,False),(1920,1080,False)]
if QUICK: SIZES=[(375,812,True),(1366,800,False)]
VIEWS=["today","upcoming","all","area:work","clients","proj","PROJECT","focus","week","notes","journal","files","settings"]
@contextlib.contextmanager
def page(w,h,touch,scheme):
    HTML=open(f"{S}/../stage_full.html",encoding="utf8").read()
    testclock.fresh()
    data={c:{os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob(f"{S}/db_live/{c}/*.json")} for c in ["tasks","notes","routine","clients","focus"]}
    gh=FakeGitHub(); gh.seed(data)
    with sync_playwright() as p:
        b=p.chromium.launch(); ctx=b.new_context(timezone_id=testclock.TZ, viewport={"width":w,"height":h},color_scheme=scheme,reduced_motion="reduce",has_touch=touch,is_mobile=touch); testclock.install(ctx)
        ctx.route("https://api.github.com/**",gh.handle)
        ctx.route(SITE+"**",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML))
        ctx.route("https://fonts.googleapis.com/**",lambda r:r.fulfill(status=200,content_type="text/css",body='@font-face{font-family:"IBM Plex Sans Arabic";src:url("https://fonts.gstatic.com/r.ttf");font-weight:100 900}'))
        ctx.route("https://fonts.gstatic.com/**",lambda r:r.fulfill(status=200,content_type="font/ttf",body=open(f"{S}/fonts/ReadexPro.ttf","rb").read()))
        pg=ctx.new_page(); pg.errs=[]; pg.on("pageerror",lambda e:pg.errs.append(str(e)))
        pg.goto(SITE); pg.evaluate("localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'good-token'}))")
        pg.reload(); pg.wait_for_timeout(900)
        yield pg
        b.close()
PROBE=r"""(minTap)=>{const W=document.documentElement.clientWidth,H=innerHeight,out={overflow:document.documentElement.scrollWidth>W+1,small:[],tiny:[],hidden:false,contrast:[]};
 const vis=e=>{const r=e.getBoundingClientRect();if(!r.width||!r.height)return false;const cs=getComputedStyle(e);return cs.visibility!=="hidden"&&cs.display!=="none"&&+cs.opacity>0.05};
 const name=e=>(e.getAttribute("aria-label")||e.title||e.textContent||e.className||e.tagName).toString().trim().replace(/\s+/g," ").slice(0,30);
 document.querySelectorAll("#view button,#view a,#view input,#view select,#view textarea,header button,.tabs button,#side button").forEach(e=>{if(!vis(e))return;const r=e.getBoundingClientRect();
   if(e.closest(".c-lw")&&e.classList.contains("c-l"))return;
   if(e.tagName==="INPUT"&&(e.type==="checkbox"||e.type==="radio")&&e.closest("label")&&e.closest("label").getBoundingClientRect().height>=minTap)return;
   if(minTap>=40&&(e.classList.contains("subprog"))&&parseFloat(getComputedStyle(e,"::before").left)<=-8)return;
   if(minTap>=40&&e.classList.contains("check")&&getComputedStyle(e,"::before").content!=="none"){const pb=getComputedStyle(e,"::before");if(parseFloat(pb.left)<=-8)return}
   if(Math.min(r.width,r.height)<minTap)out.small.push(name(e)+" "+Math.round(r.width)+"x"+Math.round(r.height))});
 const lum=c=>{const m=c.match(/[\d.]+/g);if(!m)return null;const k=c.startsWith("color(")?1:255;const [r,g,b]=m.slice(0,3).map(x=>{x/=k;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*r+.7152*g+.0722*b};
 const bgOf=e=>{for(let x=e;x;x=x.parentElement){const c=getComputedStyle(x).backgroundColor;const m=c.match(/[\d.]+/g);if(m&&(m.length<4||+m[m.length-1]>0.9))return c}return getComputedStyle(document.body).backgroundColor};
 const walker=document.createTreeWalker(document.querySelector("#view")||document.body,NodeFilter.SHOW_TEXT);let n,seen=0;
 while((n=walker.nextNode())&&seen<800){const t=n.textContent.trim();if(!t)continue;const e=n.parentElement;if(!vis(e))continue;seen++;const cs=getComputedStyle(e);const fs=parseFloat(cs.fontSize);
   if(fs<12)out.tiny.push(t.slice(0,20)+" "+fs+"px");
   if(cs.color&&!e.closest("[disabled],.done,.k-empty,input,textarea")&&+cs.opacity>0.5){const a=lum(cs.color),b=lum(bgOf(e));if(a!=null&&b!=null){const cr=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(cr<(fs>=18.66?3:4.5))out.contrast.push(t.slice(0,20)+" "+cr.toFixed(2))}}}
 const tb=document.querySelector(".tabs");if(tb&&vis(tb)&&getComputedStyle(tb).position==="fixed"){scrollTo(0,1e6);const v=document.querySelector("#view");const last=v&&[...v.querySelectorAll("*")].filter(vis).pop();
   if(last){const r=last.getBoundingClientRect(),t=tb.getBoundingClientRect();out.hidden=r.bottom>t.top+2}scrollTo(0,0)}
 out.small=[...new Set(out.small)];out.tiny=[...new Set(out.tiny)];out.contrast=[...new Set(out.contrast)];return out}"""
report={}
for (w,h,touch) in SIZES:
    for scheme in (["light","dark"] if w in (375,1366) else ["light"]):
        key=f"{w}{'t' if touch else ''}-{scheme}"
        with page(w,h,touch,scheme) as pg:
            pid=pg.evaluate("(projItems().find(t=>!t.course&&!t.book)||{}).id")
            for v in VIEWS:
                vv="project:"+pid if v=="PROJECT" else v
                before=len(pg.errs)
                pg.evaluate(f"goView('{vv}')"); pg.wait_for_timeout(150)
                r=pg.evaluate(PROBE,40 if touch else 24)
                # press every visible button on the page, then come back; errors only
                if not QUICK or True:
                    n=pg.evaluate("document.querySelectorAll('#view button').length")
                    for i in range(min(n,60)):
                        try:
                            el=pg.locator("#view button").nth(i)
                            if el.count() and el.is_visible():
                                txt=(el.get_attribute("aria-label") or el.inner_text() or "")
                                if any(x in txt for x in ["امسح","متأكد","فضّي","ابدأ من الأول","اقطع","افصل","خروج"]): continue
                                el.click(timeout=800,no_wait_after=True)
                                pg.wait_for_timeout(40)
                                pg.keyboard.press("Escape")
                                if pg.evaluate("location.href").split("#")[0]!=SITE: pg.go_back()
                                pg.evaluate(f"(()=>{{['#overlay','#kmodal','#klab','#search-ov','#paper-ov'].forEach(s=>{{const e=document.querySelector(s);if(e)e.hidden=true}});if(view!=='{vv.split(':')[0] if vv.startswith('area') else vv}')goView('{vv}')}})()")
                        except Exception as ex: pass
                r["errors"]=pg.errs[before:]
                report.setdefault(key,{})[v]=r
            print(key,"done",flush=True)
json.dump(report,open(f"{S}/audit.json","w",encoding="utf8"),ensure_ascii=False,indent=1)
# summary
for key,views in report.items():
    for v,r in views.items():
        bad=[]
        if r["errors"]: bad.append("ERR "+"; ".join(r["errors"][:2]))
        if r["overflow"]: bad.append("sideways scroll")
        if r["hidden"]: bad.append("bottom hidden under tab bar")
        if r["small"]: bad.append(f"{len(r['small'])} small taps e.g. {r['small'][:3]}")
        if r["tiny"]: bad.append(f"{len(r['tiny'])} tiny text e.g. {r['tiny'][:2]}")
        if r["contrast"]: bad.append(f"{len(r['contrast'])} low contrast e.g. {r['contrast'][:2]}")
        if bad: print(f"{key:14} {v:10} | "+" | ".join(bad))
