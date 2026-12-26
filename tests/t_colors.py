# 22 Dec 2026 (#124): the two approved looks, «ميرمية» (default) and «رمل», each in light and dark; one font and six text sizes;
# and a cue that is not a colour for the red priority and for delete buttons.
import json, re, subprocess
from harness import *
C = {  # paper side sheet ink muted line accent accent-soft blue red yellow black
 ("sage","light"): "F8F7F2 F3F2EB FCFBF8 3B3D38 676A61 E6E5DC 4F6B5A E6EBE3 6C8BAF A6554B A5824A 7C7B75",
 ("sand","light"): "F9F6F0 F4F0E8 FDFBF7 403B35 6D655A E9E3D8 75604A EEE6DA 6C8BAF A6554B A5824A 7C7B75",
 ("sage","dark"):  "0E0E0E 070707 181818 EDEDEB ABABA8 333333 B4CBBB 303030 7FAEE6 E88A7C E0BC78 ABABA8",
 ("sand","dark"):  "0E0E0E 070707 181818 EDEDEB ABABA8 333333 E3C79F 303030 7FAEE6 E88A7C E0BC78 ABABA8"}
NAMES = "paper side sheet ink muted line accent accent-soft blue red yellow black".split()
def lum(h):
    f = lambda v: v/12.92 if v <= .03928 else ((v+.055)/1.055)**2.4
    r, g, b = (f(int(h[i:i+2], 16)/255) for i in (0, 2, 4)); return .2126*r+.7152*g+.0722*b
def cr(a, b): a, b = lum(a), lum(b); return (max(a, b)+.05)/(min(a, b)+.05)
TOK = "n=>getComputedStyle(document.documentElement).getPropertyValue('--'+n).trim().replace('#','').toUpperCase()"
# every visible text whose colour is under 4.5 against the colour painted behind it (disabled controls and placeholders are not counted)
LOW = r"""()=>{const cv=document.createElement("canvas");cv.width=cv.height=1;const x=cv.getContext("2d",{willReadFrequently:true});
const rgba=c=>{x.clearRect(0,0,1,1);x.fillStyle=c;x.fillRect(0,0,1,1);const d=x.getImageData(0,0,1,1).data;return [d[0],d[1],d[2],d[3]/255]};
const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1);
const bg=el=>{const l=[];for(let e=el;e;e=e.parentElement){const c=rgba(getComputedStyle(e).backgroundColor);if(c[3]>0){l.push(c);if(c[3]>.99)break}}return l.reverse().reduce((b,c)=>over(c,b),[255,255,255,1])};
const L=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])};
const out=new Set(),w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
while(n=w.nextNode()){if(!n.textContent.trim())continue;const el=n.parentElement;if(el.closest("script,style,option,[disabled],[aria-hidden=true],.fbadge"))continue;
 const r=el.getBoundingClientRect(),s=getComputedStyle(el);if(!r.width||!r.height||s.visibility==="hidden"||el.closest(".test-flag"))continue;
 let op=1;for(let e=el;e;e=e.parentElement)op*=+getComputedStyle(e).opacity;if(op<.05)continue;
 const b=bg(el),c=rgba(s.color);c[3]*=op;const f=over(c,b),a=L(f),d=L(b),k=(Math.max(a,d)+.05)/(Math.min(a,d)+.05);
 if(k<4.45)out.add(n.textContent.trim().slice(0,22)+" "+k.toFixed(2)+" ."+(el.className||el.tagName))}
return [...out].slice(0,8)}"""
VIEWS = ["today", "all", "week", "analytics", "watch", "proj", "notes", "content", "journal", "clients", "focus", "routine", "money", "countdown", "files", "settings"]
SIZES = {12, 13, 15, 17, 20, 26}
SEEN = """()=>[...new Set([...document.querySelectorAll('body *')].filter(e=>e.offsetParent&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&!e.closest('.test-flag,.cdn-tile,.fbadge')).map(e=>parseFloat(getComputedStyle(e).fontSize)))]"""

# ---- the tokens, the choice, and that it stays
for mode in ("light", "dark"):
    with page(1280, 860, scheme=mode) as pg:
        tok = lambda n: pg.evaluate(TOK, n)
        metas = lambda: pg.evaluate("[...document.querySelectorAll('meta[name=\"theme-color\"]')].map(m=>m.content.replace('#','').toUpperCase())")
        for look in ("sage", "sand"):
            want = dict(zip(NAMES, C[look, mode].split()))
            if look == "sand":
                pg.tab("settings"); ok(pg.locator("[data-look-set]").count() == 2, f"{mode}: two looks to choose from")
                ok(pg.locator('[data-look-set="sage"][aria-pressed="true"]').count() == 1, f"{mode}: «ميرمية» is the default")
                pg.focus('[data-look-set="sand"]'); pg.keyboard.press("Enter"); pg.wait_for_timeout(150)
                ok(pg.evaluate("document.activeElement.dataset.lookSet") == "sand", f"{mode}: the keyboard stays on the button")
                ok(pg.locator('[data-look-set="sand"][aria-pressed="true"]').count() == 1, f"{mode}: «رمل» is marked")
                pg.reload(); pg.wait_for_timeout(900)
            got = {n: tok(n) for n in NAMES}
            ok(got == want, f"{look} {mode}: the approved colours {[(n, got[n], want[n]) for n in NAMES if got[n] != want[n]]}")
            if mode == "dark":  # 22 Dec 2026: dark is black, not dark green: no surface or filled button has a colour cast
                cast = {n: tok(n) for n in ("paper", "side", "sheet", "grid", "line", "hair", "accent-soft")}
                cast = {n: h for n, h in cast.items() if not h[0:2] == h[2:4] == h[4:6]}
                ok(not cast, f"{look} {mode}: surfaces are neutral {cast}")
                r = cr(tok("accent-soft"), tok("sheet")); ok(r >= 1.3, f"{look} {mode}: the chosen item stands out from a card ({r:.2f})")
                edge = "".join("%02X" % int(v) for v in re.findall(r"\d+", pg.evaluate("(()=>{const b=document.createElement('button');b.className='btn primary';document.body.append(b);const o=getComputedStyle(b).backgroundColor;b.remove();return o})()"))[:3])
                ok(cr(edge, tok("sheet")) >= 3, f"{look} {mode}: the main button stands out from a card {edge}")
                pg.evaluate("document.body.insertAdjacentHTML('beforeend','<div id=tour class=tour-dim></div>')")
                dim = pg.evaluate("getComputedStyle(document.querySelector('#tour')).backgroundColor"); pg.evaluate("document.querySelector('#tour').remove()")
                ok(dim == "rgba(0, 0, 0, 0.6)", f"{look} {mode}: the tour dims with black ({dim})")
            ok(set(metas()) == {want["paper"]}, f"{look} {mode}: the browser bar has the paper colour {metas()}")
            surfaces = [want[s] for s in ("paper", "side", "sheet")] + [tok("grid")]
            low = [(n, s) for n in ("ink", "muted", "accent") for s in surfaces if cr(want[n], s) < 4.5]
            low += [("red", s) for s in surfaces[:3] if cr(want["red"], s) < 4.5] + [("accent", "soft")]*(cr(want["accent"], want["accent-soft"]) < 4.5)
            ok(not low, f"{look} {mode}: text colours reach 4.5 {low}")
            low = [(n, s) for n in ("blue", "red", "yellow", "black") for s in surfaces[:3] if cr(want[n], s) < 3]
            ok(not low, f"{look} {mode}: priority colours reach 3 {low}")
            dot = pg.evaluate("(()=>{const m=getComputedStyle(document.documentElement).getPropertyValue('--dot').trim();return m==='transparent'?0:+m.match(/[\\d.]+(?=\\)$)/)[0]})()")
            ok((dot > 0) == (mode == "light"), f"{look} {mode}: paper dots only in light ({dot})")
            bad = {}; sizes = set()
            for v in VIEWS:
                pg.tab(v); pg.mouse.move(1, 1); l = pg.evaluate(LOW); sizes |= set(pg.evaluate(SEEN))
                if l: bad[v] = l
            ok(not bad, f"{look} {mode}: readable text on every page {json.dumps(bad, ensure_ascii=False)}")
            ok(not {s for s in sizes if s < 28} - SIZES, f"{look} {mode}: six text sizes on screen {sorted(sizes)}")
        # the device changes between light and dark while the page is open: the browser bar follows
        other = "dark" if mode == "light" else "light"
        pg.emulate_media(color_scheme=other); pg.wait_for_timeout(100)
        ok(set(metas()) == {C["sand", other].split()[0]}, f"{mode}: the browser bar follows the device to {other} {metas()}")
        pg.evaluate("LS.setItem('daftar-look','<b>x')"); pg.reload(); pg.wait_for_timeout(900)
        ok(tok("accent") == C["sage", other].split()[6], "an unknown saved look falls back to «ميرمية»")

# ---- controls: the switch shows its knob, the main buttons are one filled kind (t_main_action.py), the chosen look stands out from its bar
for mode in ("light", "dark"):
    with page(1280, 860, scheme=mode) as pg:
        bgc = "([s,p])=>getComputedStyle(document.querySelector(s),p||null).backgroundColor"
        hx = lambda s, p="": "".join("%02X" % int(float(v)) for v in re.findall(r"[\d.]+", pg.evaluate(bgc, [s, p]))[:3])
        pg.tab("settings"); r = cr(hx(".swt:checked", "::after"), hx(".swt:checked")); ok(r >= 3, f"{mode}: the knob of a switch that is on can be seen ({r:.1f})")
        sheet = pg.evaluate(TOK, "sheet"); ok(hx("[data-look-set][aria-pressed=true]") == sheet, f"{mode}: the chosen look sits on the sheet colour")
        acc = pg.evaluate(TOK, "accent"); pg.tab("content"); got = hx(".ct-btn.pri"); ok(got == acc, f"{mode}: «فيديو جديد» is filled like the other main buttons ({got}, {acc})")

# ---- coloured notes with a «كلود» label, the running timer's bar, and a device that refuses to save the choice
for mode in ("light", "dark"):
    with page(1280, 860, scheme=mode) as pg:
        pg.tab("notes"); bad = {}
        for look in ("sage", "sand"):
            pg.evaluate(f"document.documentElement.dataset.look='{look}'")
            for c in "coral peach sand mint sage fog storm dusk blossom clay chalk".split():
                pg.evaluate(f"document.querySelectorAll('.kcard').forEach(e=>e.dataset.c='{c}')"); l = pg.evaluate(LOW)
                if l: bad[look, c] = l
        ok(pg.locator(".kcard .k-by").count() > 0 and not bad, f"{mode}: coloured notes can be read, labels too {bad}")
        pg.evaluate("document.documentElement.dataset.look='sage'"); pg.tab("focus"); pg.locator("#view .btn.primary").first.click(); pg.tab("today"); pg.wait_for_selector(".pomo-what small")
        l = pg.evaluate(LOW); ok(not l, f"{mode}: the running timer's bar can be read {l}")
        pg.tab("settings"); pg.evaluate("()=>{Storage.prototype.setItem=()=>{throw new Error('full')}}"); pg.click('[data-look-set="sand"]')
        ok(until(pg, "/ماتحفظش/.test(document.querySelector('.toast')?.textContent||'')"), f"{mode}: a choice that was not saved says so")

# ---- 22 Dec review: note labels in every hue, and the calendar of the date picker (it came to main after these colours were written)
for mode in ("light", "dark"):
    with page(1280, 860, scheme=mode) as pg:
        for look in ("sage", "sand"):
            pg.evaluate(f"document.documentElement.dataset.look='{look}'"); pg.tab("notes")
            pg.evaluate("""()=>{const b=document.createElement('div');b.id='hues';b.style.background='var(--sheet)';for(let h=0;h<360;h+=15)for(const on of [false,true])b.insertAdjacentHTML('beforeend',`<button class="lab-chip" style="--lh:${h}" aria-pressed="${on}">h${h}${on?' on':''} <small>3</small></button>`);
              document.querySelectorAll('body>*').forEach(e=>e.hidden=true);document.body.append(b)}""")
            l = pg.evaluate(LOW); ok(not l, f"{look} {mode}: note labels can be read in every hue {l}")
            pg.reload(); pg.wait_for_timeout(900); pg.evaluate(f"document.documentElement.dataset.look='{look}'")
            pg.evaluate("openEditor(null)"); pg.wait_for_timeout(200); pg.evaluate("()=>{const i=document.querySelector('#f-due');i.value=plusDays(1);i.closest('[hidden]')&&(i.closest('[hidden]').hidden=false);pkOpen(i)}"); pg.wait_for_selector("#pk [aria-pressed=true]")
            pg.mouse.move(1, 1); pg.wait_for_timeout(250)
            rgb = lambda s: "".join("%02X" % int(float(v)) for v in re.findall(r"[\d.]+", pg.evaluate("s=>getComputedStyle(document.querySelector(s)).backgroundColor", s))[:3])
            r = cr(rgb("#pk [aria-pressed=true]"), rgb("#pk")); ok(r >= 3, f"{look} {mode}: the chosen day stands out in the calendar ({r:.1f})")
            l = pg.evaluate(LOW); ok(not l, f"{look} {mode}: and its number can be read {l}")

# ---- not colour alone
with page(400, 900) as pg:
    pg.tab("all")
    mark = "s=>{const e=document.querySelector(s);return e?getComputedStyle(e,'::before').content:null}"
    ok("!" in (pg.evaluate(mark, "#view .task.p-red:not(.is-done) .check") or ""), "a red task has «!» in its box")
    ok("!" not in (pg.evaluate(mark, "#view .task.p-blue:not(.is-done) .check") or ""), "a blue task does not")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "no sideways scroll on a phone")
    ok("IBM Plex Sans Arabic" in pg.evaluate("getComputedStyle(document.body).fontFamily").split(",")[0], "the font is IBM Plex Sans Arabic")

    # a red task with a finished step, a blue step and a red one: only the red open step gets its own «!»
    pid = pg.evaluate("""async()=>{const p=tasks.find(t=>!t.parentId&&t.status!=='done');await write(p.id,{pri:'red'});
      const k=[['blue','open'],['red','done'],['red','open']];for(let i=0;i<3;i++)await col.doc('sx'+i).set({title:'خطوة '+i,parentId:p.id,area:p.area,pri:k[i][0],status:k[i][1],createdAt:Date.now()+i});return p.id}""")
    until(pg, "tasks.filter(t=>t.id.startsWith('sx')).length===3"); pg.evaluate(f"expanded.add('{pid}');render()"); pg.wait_for_timeout(200)
    box = lambda i: f'#view [data-toggle="{i}"]'
    got = ["!" in (pg.evaluate(mark, box(i)) or "") for i in (pid, "sx0", "sx1", "sx2")]
    ok(got == [True, False, False, True], f"«!» only on open red boxes, not on the steps under them (task, blue, done, red: {got})")
    ok("مهم جداً" in pg.get_attribute(box("sx2"), "aria-label") and "مهم جداً" not in pg.get_attribute(box("sx0"), "aria-label"), "a screen reader hears the priority of a step too")
    ok(pg.evaluate("s=>getComputedStyle(document.querySelector(s)).backgroundColor", box("sx0")) == "rgba(0, 0, 0, 0)", "a blue step under a red task keeps its own box")
    pg.hover(box(pid)); ok("!" not in (pg.evaluate(mark, box(pid)) or ""), "under the mouse the tick replaces «!»")
    pg.evaluate(f"openEditor(tasks.find(t=>t.id==='{pid}'))"); pg.wait_for_timeout(300)
    ok("!" in (pg.evaluate(mark, "#editor .ed-check.p-red") or ""), "the open task shows «!» too")
    pg.evaluate("closeEditor()"); pg.mouse.move(1, 1)
    # a finger: the box still takes taps 11px around it
    cdp = pg.context.new_cdp_session(pg); cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5}); cdp.send("Emulation.setEmitTouchEventsForMouse", {"enabled": True, "configuration": "mobile"})
    ok(pg.evaluate("matchMedia('(pointer:coarse)').matches"), "a finger screen")
    top = pg.evaluate("s=>getComputedStyle(document.querySelector(s),'::before').top", box(pid)); ok(top == "-11px", f"a red box keeps its full tap area ({top})")

# ---- light and dark picked by hand, against the device's own setting
for os_, mode in (("dark", "light"), ("light", "dark")):
    with page(1280, 860, scheme=os_) as pg:
        for look in ("sage", "sand"):
            pg.evaluate(f"LS.setItem('daftar-look','{look}');LS.setItem('daftar-theme','{mode}')"); pg.reload(); pg.wait_for_timeout(600)
            want = dict(zip(NAMES, C[look, mode].split())); got = {n: pg.evaluate(TOK, n) for n in NAMES}
            ok(got == want, f"{look}, {mode} by hand on a {os_} device: the approved colours")
            on = pg.evaluate(TOK, "ct-on-accent"); r = min(cr(on, want["accent"]), cr(on, want["red"])); ok(r >= 4.5, f"{look} {mode}: marks on the accent and on red can be read ({r:.1f})")

# ---- the sources: sizes, the font link, no colour of the old identity left behind, the app files
D = os.path.dirname(S); rd = lambda p: open(f"{D}/{p}", encoding="utf8").read()
css = rd("src/css/base.css") + rd("src/css/app.css"); js = "".join(open(f, encoding="utf8").read() for f in glob.glob(f"{D}/src/js/*.js"))
own = css.split("/* countdown (#110) */")[0] + css.split("/* share:end */")[1]   # countdown posters keep their own pens and scale
px = sorted({float(m) for m in re.findall(r"font-size:([\d.]+)px", own + js + rd("src/index.html"))})
ok(not [p for p in px if p < 28 and p not in SIZES], f"source: only the six sizes below 28px {px}")
old = [h for h in "2557B8 8DB6F7 FBF8F1 24201B D9691F F28A3A feefc3 41331c 232a38 eef1f6 F2F4F1 15181E 2747A0 202124 a142f4".split() if re.search("#"+h, own + js, re.I)]
ok(not old, f"source: no colour of the old identity {old}")
ok("family=IBM+Plex+Sans+Arabic:wght@400;500;600" in rd("src/index.html") and "Readex" not in rd("src/index.html") + css, "source: loads Plex only")
for name, src, sel in (("the tick", css, ".task.ticking .check::after"), ("the sync error mark", css, "header #sync.err i::after"), ("the welcome logo", rd("scripts/patch_demo.py"), ".wl-logo{")):
    rule = src[src.index(sel):].split("}")[0]; ok("var(--ct-on-accent)" in rule and "#" not in rule.split("{")[1], f"source: {name} follows the look")
for k in ("live", "test", "demo", "beta"):
    m = json.loads(rd(f"src/pwa/{k}/manifest.webmanifest")); ok(m["background_color"] == m["theme_color"] == "#F8F7F2", f"{k}: the installed app opens on the paper colour")
done()
