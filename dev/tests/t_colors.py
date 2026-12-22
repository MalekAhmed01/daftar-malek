# 22 Dec 2026 (#124): the two approved looks, «ميرمية» (default) and «رمل», each in light and dark; one font and six text sizes;
# and a cue that is not a colour for the red priority and for delete buttons.
import json, re, subprocess
from harness import *
C = {  # paper side sheet ink muted line accent accent-soft blue red yellow black
 ("sage","light"): "F8F7F2 F3F2EB FCFBF8 3B3D38 676A61 E6E5DC 4F6B5A E6EBE3 6C8BAF A6554B A5824A 7C7B75",
 ("sand","light"): "F9F6F0 F4F0E8 FDFBF7 403B35 6D655A E9E3D8 75604A EEE6DA 6C8BAF A6554B A5824A 7C7B75",
 ("sage","dark"):  "161715 0F100E 212320 F0EFE9 B8B9B0 3A3D37 A8D0B6 26382D 7FAEE6 E88A7C E0BC78 B8B9B0",
 ("sand","dark"):  "161715 0F100E 212320 F0EFE9 B8B9B0 3A3D37 E3C79F 3E3223 7FAEE6 E88A7C E0BC78 B8B9B0"}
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
VIEWS = ["today", "all", "week", "projects", "notes", "content", "journal", "clients", "focus", "routine", "money", "countdown", "files", "settings"]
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

# ---- controls: the switch shows its knob, the main buttons are one quiet kind, the chosen look stands out from its bar
for mode in ("light", "dark"):
    with page(1280, 860, scheme=mode) as pg:
        bgc = "([s,p])=>getComputedStyle(document.querySelector(s),p||null).backgroundColor"
        hx = lambda s, p="": "".join("%02X" % int(float(v)) for v in re.findall(r"[\d.]+", pg.evaluate(bgc, [s, p]))[:3])
        pg.tab("settings"); r = cr(hx(".swt:checked", "::after"), hx(".swt:checked")); ok(r >= 3, f"{mode}: the knob of a switch that is on can be seen ({r:.1f})")
        sheet = pg.evaluate(TOK, "sheet"); ok(hx("[data-look-set][aria-pressed=true]") == sheet, f"{mode}: the chosen look sits on the sheet colour")
        soft = pg.evaluate(TOK, "accent-soft"); pg.tab("content"); got = hx(".ct-btn.pri"); ok(got == soft, f"{mode}: «فيديو جديد» is as quiet as the other main buttons ({got}, {soft})")

# ---- not colour alone
with page(400, 900) as pg:
    pg.tab("all")
    mark = "s=>{const e=document.querySelector(s);return e?getComputedStyle(e,'::before').content:null}"
    ok("!" in (pg.evaluate(mark, "#view .task.p-red:not(.is-done) .check") or ""), "a red task has «!» in its box")
    ok("!" not in (pg.evaluate(mark, "#view .task.p-blue:not(.is-done) .check") or ""), "a blue task does not")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "no sideways scroll on a phone")
    ok("IBM Plex Sans Arabic" in pg.evaluate("getComputedStyle(document.body).fontFamily").split(",")[0], "the font is IBM Plex Sans Arabic")

# ---- the sources: sizes, the font link, no colour of the old identity left behind, the app files
D = os.path.dirname(S); rd = lambda p: open(f"{D}/{p}", encoding="utf8").read()
css = rd("src/css/base.css") + rd("src/css/app.css"); js = "".join(open(f, encoding="utf8").read() for f in glob.glob(f"{D}/src/js/*.js"))
own = css.split("/* countdown (#110) */")[0] + css.split("/* share:end */")[1]   # countdown posters keep their own pens and scale
px = sorted({float(m) for m in re.findall(r"font-size:([\d.]+)px", own + js + rd("src/index.html"))})
ok(not [p for p in px if p < 28 and p not in SIZES], f"source: only the six sizes below 28px {px}")
old = [h for h in "2557B8 8DB6F7 FBF8F1 24201B D9691F F28A3A feefc3 41331c 232a38 eef1f6 F2F4F1 15181E 2747A0".split() if re.search("#"+h, own + js, re.I)]
ok(not old, f"source: no colour of the old identity {old}")
ok("family=IBM+Plex+Sans+Arabic:wght@400;500;600" in rd("src/index.html") and "Readex" not in rd("src/index.html") + css, "source: loads Plex only")
for k in ("live", "test", "demo", "beta"):
    m = json.loads(rd(f"pwa/{k}/manifest.webmanifest")); ok(m["background_color"] == m["theme_color"] == "#F8F7F2", f"{k}: the installed app opens on the paper colour")
done()
