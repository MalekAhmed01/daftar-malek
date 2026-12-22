import subprocess, json, os
C={"live":("#2747A0","#1B3478","دفتر مالك","./"),"test":("#E07A1F","#B35A10","دفتر مالك تجربة","./"),"demo":("#18A058","#117040","دفتري","./")}
def tab(c1,c2):  # favicon: notebook, spine on the right (Arabic binding), red ribbon, white tick
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="7" y="4" width="50" height="56" rx="10" fill="{c2}"/>'
            f'<rect x="7" y="4" width="40" height="56" rx="10" fill="{c1}"/><rect x="37" y="4" width="10" height="56" fill="{c1}"/>'
            f'<path d="M15 4h8v16l-4-3.2-4 3.2z" fill="#E5483B"/><path d="M19 34l7 7 13-15" fill="none" stroke="#fff" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
def app(c1,c2):  # app icon: full bleed colour, white page with tick, red ribbon
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" fill="{c1}"/>'
            f'<rect x="136" y="104" width="240" height="304" rx="28" fill="{c2}"/><rect x="136" y="104" width="204" height="304" rx="28" fill="#fff"/><rect x="300" y="104" width="40" height="304" fill="#fff"/>'
            f'<path d="M168 104h40v80l-20-16-20 16z" fill="#E5483B"/><path d="M190 262l42 42 80-90" fill="none" stroke="{c1}" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/></svg>')
from playwright.sync_api import sync_playwright
_p=sync_playwright().start();_b=_p.chromium.launch()
def R(svg,size,out):
    pg=_b.new_page(viewport={"width":size,"height":size});pg.set_content(f'<html><body style="margin:0;background:transparent">{svg.replace("<svg ",f"<svg width={size} height={size} ",1)}</body></html>')
    pg.screenshot(path=out,omit_background=True);pg.close()
for k,(c1,c2,name,start) in C.items():
    os.makedirs(k,exist_ok=True); open(f"{k}/tab.svg","w").write(tab(c1,c2)); open(f"{k}/app.svg","w").write(app(c1,c2))
    for s in (180,192,512): R(app(c1,c2),s,f"{k}/icon-{s}.png")
    json.dump({"name":name,"short_name":name,"lang":"ar","dir":"rtl","start_url":start,"scope":start,"display":"standalone","background_color":"#F8F7F2","theme_color":"#F8F7F2",
      "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png","purpose":"any maskable"},{"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]},
      open(f"{k}/manifest.webmanifest","w",encoding="utf8"),ensure_ascii=False,indent=1)
    R(tab(c1,c2),64,f"{k}/tab-preview.png")
_b.close();_p.stop();print("ok")
