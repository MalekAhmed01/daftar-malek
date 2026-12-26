from harness import *
import json, re
# 25 Dec 2026, six-section review: the main button inside a page was paler than «إضافة» in the side list. Now it is filled, and a page has one of them.
def lum(c):
    f = lambda v: v/12.92 if v <= .03928 else ((v+.055)/1.055)**2.4
    r, g, b = [f(int(float(x))/255) for x in re.findall(r"[\d.]+", c)[:3]]; return .2126*r+.7152*g+.0722*b
def cr(a, b): a, b = sorted((lum(a), lum(b)), reverse=True); return (a+.05)/(b+.05)
FILLED = """()=>{const probe=document.createElement('i');probe.style.background='var(--accent)';document.body.append(probe);const acc=getComputedStyle(probe).backgroundColor;probe.remove();
  return [...document.querySelectorAll('#view :is(.btn,.ct-btn)')].filter(e=>e.offsetParent&&getComputedStyle(e).backgroundColor===acc).map(e=>({t:e.innerText.trim(),bg:getComputedStyle(e).backgroundColor,ink:getComputedStyle(e).color}))}"""
STATES = [("focus", "", "ابدأ"), ("watch", "", "إضافة"), ("countdown", "", "عد جديد"), ("content", "", "فيديو جديد"), ("files", "", "ضيف ملف"),
          ("countdown", "document.querySelector('[data-cdn-add]').click()", "احفظ"),
          ("focus", "document.querySelector('[data-goalnew]').click()", "ابدأ"),
          ("clients", "", "أضف"), ("clients", "document.querySelector('[data-cledit]').click()", "احفظ"),
          ("clients", "document.querySelector('[data-cledit]').click();dlForm={client:clEdit,id:'',row:null,odd:{},v:{count:'',start:today(),end:'',price:'',cur:'EGP',bdone:'',bpaid:''}};folded.delete('cl:'+clEdit);clOpen=clEdit;render()", "حفظ"),
          ("today", "meetings=[{id:'mm',title:'Sample call',date:today(),time:'23:50'}];qaState.t='x';meetEdit='mm';render()", "احفظ"),
          ("content", "document.querySelector('[data-ctpick]').click();document.querySelector('.ct-board [data-vid]').click()", "أرشفة"),
          ("team", "team=[{id:'p1',name:'Sample'}];teamEdit='p1';tmNewOpen=true;render()", "احفظ")]
for look, mode, dark in (("sage", "light", ""), ("sage", "dark", ""), ("sand", "light", ""), ("sand", "dark", ""), ("sage", "dark", "graphite")):
    with page(1280, 860, scheme=mode) as pg:
        pg.gh.put_text("data/videos.json", json.dumps({"v1": {"title": "Sample video", "status": "idea", "order": 100, "f": {}, "createdAt": 1700000000000}}))
        pg.evaluate("for(const k of Object.keys(localStorage))if(k.endsWith('gh-cache'))localStorage.removeItem(k)"); pg.reload(); until(pg, "loaded"); pg.wait_for_timeout(600)
        name = f"{look} {mode} {dark}".strip()
        pg.evaluate("([l,d])=>{document.documentElement.dataset.look=l;if(d)document.documentElement.dataset.dark=d}", [look, dark])
        for v, js, text in STATES:
            pg.tab(v)
            if js: pg.evaluate("()=>{"+js+"}"); pg.wait_for_timeout(120)
            got = pg.evaluate(FILLED)
            ok(len(got) == 1 and text in got[0]["t"], f"{name}: {v}{' (open)' if js else ''}: one filled button, «{text}» {[g['t'] for g in got]}")
            ok(all(cr(g["bg"], g["ink"]) >= 4.5 for g in got), f"{name}: {v}: its words can be read {[round(cr(g['bg'], g['ink']), 1) for g in got]}")
            pg.evaluate("()=>{cdnDraft=null;clEdit=dlForm=dlPay=meetEdit=null;qaState.t=''}")
done()
