from harness import *
import json
JS=r"""()=>{const lum=c=>{const m=c.match(/[\d.]+/g).map(Number);const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(m[0])+.7152*f(m[1])+.0722*f(m[2])};
const bgOf=el=>{while(el){const b=getComputedStyle(el).backgroundColor;if(b&&!b.startsWith("rgba(0, 0, 0, 0")&&b!=="transparent")return b;el=el.parentElement}return "rgb(255,255,255)"};
const out={small:0,tiny:[],fonts:{},lowc:[],texts:0};
document.querySelectorAll("#view button,#view [role=button],#view select,#view input,header button,#tabs button").forEach(b=>{const r=b.getBoundingClientRect();if(!r.width)return;if(r.height<24||r.width<24){out.small++;if(out.tiny.length<12)out.tiny.push((b.textContent||b.getAttribute("aria-label")||b.tagName).trim().slice(0,18)+" "+Math.round(r.width)+"x"+Math.round(r.height))}});
const w=document.createTreeWalker(document.querySelector(".wrap"),NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){if(!n.textContent.trim())continue;const el=n.parentElement;const cs=getComputedStyle(el);if(el.offsetParent===null)continue;out.texts++;const fs=Math.round(parseFloat(cs.fontSize));out.fonts[fs]=(out.fonts[fs]||0)+1;
 const L1=lum(cs.color),L2=lum(bgOf(el));const cr=(Math.max(L1,L2)+.05)/(Math.min(L1,L2)+.05);if(cr<4.5&&out.lowc.length<10)out.lowc.push(n.textContent.trim().slice(0,20)+" "+cr.toFixed(2)+" "+fs+"px")}
const q=document.querySelector("#qa-title");out.quickY=q?Math.round(q.getBoundingClientRect().top+scrollY):null;
out.firstTaskY=(()=>{const t=document.querySelector(".task");return t?Math.round(t.getBoundingClientRect().top+scrollY):null})();
out.reds=[...document.querySelectorAll("#view .late,#view [class*=late]")].length;
out.rowButtons=document.querySelector(".task")?document.querySelector(".task").querySelectorAll("button").length:0;
return out}"""
for (w,h) in [(1280,900),(390,844)]:
  with page(w,h) as pg:
    for v in ["today","all"]:
      pg.tab(v);pg.wait_for_timeout(200);pg.mouse.move(1,1);print(w,v,json.dumps(pg.evaluate(JS),ensure_ascii=False))
done()
