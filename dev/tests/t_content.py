import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, S

# screenshots go to a git-ignored folder; set SHOTS_DIR=shots to refresh the tracked reference images on purpose
SHOTS = os.path.join(S, os.environ.get("SHOTS_DIR", os.path.join("out", "shots")))
os.makedirs(SHOTS, exist_ok=True)

SEED_VIDEOS = {
    "v1": {"title": "تايمنج الصوت الغلط", "status": "idea", "order": 100, "f": {"type": "خبرة مونتاج"}, "createdAt": 1700000001000, "updatedAt": 1700000001000},
    "v2": {"title": "ليه شركات الماركيتنج بتحتار", "status": "idea", "order": 200, "f": {"type": "جذب عملاء"}, "createdAt": 1700000002000, "updatedAt": 1700000002000},
    "v3": {"title": "وقف الترانزيشنز الزيادة", "status": "script", "order": 100, "f": {"type": "خبرة مونتاج"}, "createdAt": 1700000003000, "updatedAt": 1700000003000},
    "v4": {"title": "كل كلمة = دليل بصري", "status": "film", "order": 100, "f": {"type": "خبرة مونتاج"}, "createdAt": 1700000004000, "updatedAt": 1700000004000},
    "v5": {"title": "تيكست للفيديو", "status": "edit", "order": 100, "f": {"type": "خبرة مونتاج", "publishDate": "2026-12-03"}, "createdAt": 1700000005000, "updatedAt": 1700000005000},
    "v6": {"title": "إيديتور بـ500 وإيديتور بـ5000", "status": "done", "order": 100, "f": {"type": "دراسة حالة", "publishDate": "2026-11-12", "tiktok": 9200, "facebook": 2900, "youtube": 1000}, "createdAt": 1700000006000, "updatedAt": 1700000006000},
    "v7": {"title": "أول فيديو في حياتي", "status": "done", "order": 200, "f": {"type": "قصة شخصية", "publishDate": "2026-11-02", "tiktok": 3800, "facebook": 800, "youtube": 300}, "createdAt": 1700000007000, "updatedAt": 1700000007000},
}

SEED_SCRIPTS = {
    "v1": {
        "mode": "sections",
        "sections": {
            "hook": "الصوت ممكن يكون حلو جدًا، وبرضه يبوظلك الفيديو كله.",
            "context": "أحيانًا المشكلة مش في الـ Sound Effect نفسه، المشكلة في فريم واحد.",
            "value": "جرّب نفس الـ Cut بتلات طرق.",
            "payoff": "الـ Sound Design توقيت.",
            "cta": "اعمل فولو عشان معلومات أكتر.",
        },
        "body": "ملاحظة قديمة في النص الحر",
        "at": 1700000001000,
    },
    "v4": {
        "mode": "free",
        "sections": {},
        "body": "أفكار تصوير الفيديو:\n- مشهد افتتاحي سريع",
        "at": 1700000004000,
    },
}

def seed_content(pg, videos=None, scripts=None, cfg=None):
    pg.gh.put_text("data/videos.json", json.dumps(videos if videos is not None else SEED_VIDEOS, ensure_ascii=False, indent=1) + "\n", "seed")
    if scripts is not None:
        pg.gh.put_text("data/videoscripts.json", json.dumps(scripts, ensure_ascii=False, indent=1) + "\n", "seed")
    if cfg is not None:
        existing_cfg = pg.gh.load_json("config")
        existing_cfg["content"] = cfg
        pg.gh.put_text("data/config.json", json.dumps(existing_cfg, ensure_ascii=False, indent=1) + "\n", "seed")
    pg.gh.commits.clear()
    pg.gh.calls.clear()
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache');")
    pg.reload()
    pg.wait_for_timeout(900)


# ==================== 1. Desktop 1440 Light: full feature suite ====================
with page(1440, 900, scheme="light") as pg:
    pg.set_default_timeout(5000)
    seed_content(pg, SEED_VIDEOS, SEED_SCRIPTS)

    # videoscripts must NOT be fetched before opening a card
    script_gets_before = [c for c in pg.gh.calls if "videoscripts" in c[1]]
    ok(len(script_gets_before) == 0, "videoscripts not subscribed on app boot")

    # Sidebar item exists next to Notes & routes to #/content
    pg.click('#side-list [data-nav="content"]')
    pg.wait_for_timeout(300)
    ok(pg.evaluate("view==='content' && location.hash==='#/content'"), "nav to content sets view and #/content hash")
    ok(pg.evaluate("!document.body.classList.contains('dock-on')"), "old dock is hidden on content page")

    # Default config (config/content absent): 6 columns with exact counts
    cols = pg.locator(".ct-col")
    ok(cols.count() == 6, f"default config shows 6 columns (got {cols.count()})")
    counts = pg.evaluate("[...document.querySelectorAll('.ct-col')].map(c=>[c.dataset.ctcol, c.querySelector('.ct-cnt').textContent.trim()])")
    ok(counts == [["idea", "2"], ["script", "1"], ["film", "1"], ["edit", "1"], ["post", "0"], ["done", "2"]], f"6 column counts accurate: {counts}")
    ok("اسحب فيديو هنا أو دوس +" in pg.locator('.ct-col[data-ctcol="post"] .ct-empty').inner_text(), "empty column shows empty hint")
    ok("13.1K مشاهدة" in pg.locator('.ct-card[data-vid="v6"]').inner_text(), "board card sums views fields")

    pg.screenshot(path=os.path.join(SHOTS, "content_board_light.png"))

    # Status move via «انقل لـ…» modifies videos ONLY and does NOT write videoscripts
    pg.gh.commits.clear()
    pg.click('.ct-card[data-vid="v5"] [data-ctmove="v5"]')
    pg.wait_for_timeout(150)
    pg.click('[data-ctmoveto="v5|post"]')
    pg.wait_for_timeout(1100)
    ok(pg.gh.load_json("videos")["v5"]["status"] == "post", "move menu updates status in videos.json")
    mv_commits = [p for p, _ in pg.gh.commits]
    ok("data/videos.json" in mv_commits and "data/videoscripts.json" not in mv_commits, f"move menu writes videos only, not videoscripts: {mv_commits}")

    # Drag & drop across columns modifies videos ONLY and does NOT write videoscripts
    pg.gh.commits.clear()
    src_box = pg.locator('.ct-card[data-vid="v5"]').bounding_box()
    dst_box = pg.locator('.ct-col[data-ctcol="edit"]').bounding_box()
    pg.mouse.move(src_box["x"] + src_box["width"] / 2, src_box["y"] + src_box["height"] / 2)
    pg.mouse.down()
    pg.mouse.move(src_box["x"] + src_box["width"] / 2 + 20, src_box["y"] + 20, steps=4)
    ok(pg.locator(".ct-card.ct-lift").count() == 1 and pg.locator(".ct-slot").count() == 1, "drag lifts card and shows drop slot")
    pg.mouse.move(dst_box["x"] + dst_box["width"] / 2, dst_box["y"] + 80, steps=10)
    pg.wait_for_timeout(150)
    pg.mouse.up()
    pg.wait_for_timeout(1100)
    ok(pg.gh.load_json("videos")["v5"]["status"] == "edit", "drag moves card back to edit in videos.json")
    drag_commits = [p for p, _ in pg.gh.commits]
    ok("data/videos.json" in drag_commits and "data/videoscripts.json" not in drag_commits, f"drag writes videos only, not videoscripts: {drag_commits}")

    # Esc cancels drag without writing
    pg.gh.commits.clear()
    src_box = pg.locator('.ct-card[data-vid="v5"]').bounding_box()
    dst_box = pg.locator('.ct-col[data-ctcol="post"]').bounding_box()
    pg.mouse.move(src_box["x"] + src_box["width"] / 2, src_box["y"] + src_box["height"] / 2)
    pg.mouse.down()
    pg.mouse.move(dst_box["x"] + dst_box["width"] / 2, dst_box["y"] + 80, steps=8)
    pg.keyboard.press("Escape")
    pg.mouse.up()
    pg.wait_for_timeout(400)
    ok(pg.locator('.ct-col[data-ctcol="edit"] .ct-card[data-vid="v5"]').count() == 1, "Esc cancels drag and keeps card in edit")

    # Open card in side panel (default on 1440) -> lazily loads videoscripts
    pg.click('.ct-card[data-vid="v1"]')
    pg.wait_for_timeout(700)
    ok(pg.locator("#ct-panel .ct-detail").is_visible(), "card opens in side panel on 1440")
    heads = pg.evaluate("[...document.querySelectorAll('#ct-panel .ct-bk-h')].map(e=>e.textContent)")
    ok(heads == ["Hook", "Context", "Value", "Payoff", "CTA"], f"videoscripts loaded lazily; old sections show as heading blocks: {heads}")
    ok(pg.evaluate("document.querySelector('#ct-panel .ct-bk-p').textContent").startswith("الصوت ممكن"), "section text sits under its heading as a text block")
    ok(pg.evaluate("document.querySelectorAll('#ct-panel .ct-bk-h.ct-c-green').length") == 5, "converted headings get the green background")
    ok(pg.gh.load_json("videoscripts").get("v1", {}).get("mode") == "sections", "opening an old script does not rewrite it")
    pg.screenshot(path=os.path.join(SHOTS, "content_panel_light.png"))

    # Editing a block saves the script as blocks (the old mode / sections / body are replaced)
    hook_p = pg.locator('#ct-panel .ct-bk-p').first
    hook_p.fill("هوك معدل للتجربة")
    pg.wait_for_timeout(1400)
    saved_s1 = pg.gh.load_json("videoscripts").get("v1", {})
    texts = [b["x"] for b in saved_s1.get("blocks", [])]
    ok("هوك معدل للتجربة" in texts and "mode" not in saved_s1 and "sections" not in saved_s1, f"edit saves blocks and drops the old fields: {texts[:3]}")
    ok([b["t"] for b in saved_s1["blocks"]].count("h") == 5, "headings survive the save")

    # Enter splits: the text after the caret goes to a new block under it
    n0 = pg.locator('#ct-panel [data-ctbk]').count()
    hook_p.click(); hook_p.evaluate("el=>ctFocusAt(el.dataset.ctbk,null)"); pg.keyboard.press("Enter")
    pg.wait_for_timeout(200)
    ok(pg.locator('#ct-panel [data-ctbk]').count() == n0 + 1, "Enter makes a new block")
    act_id = pg.evaluate("(()=>{const p=ctSelPts();return p?ctEd().blocks[p.s.i].id:null})()")
    ok(act_id and act_id != hook_p.get_attribute("data-ctbk"), "caret moves into the new block")
    pg.keyboard.type("سطر جديد")
    # «/» menu: filter, pick with Enter
    pg.keyboard.press("Enter"); pg.keyboard.type("/")
    pg.wait_for_timeout(150)
    ok(pg.locator(".ct-slash").is_visible() and pg.locator(".ct-slash [data-ctslash]").count() == 6, "typing / in an empty block opens the block list")
    pg.keyboard.type("نقط")
    pg.wait_for_timeout(150)
    ok(pg.locator(".ct-slash [data-ctslash]").count() == 1, "the list filters while typing")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(200)
    ok(pg.locator(".ct-slash").count() == 0 and pg.evaluate("ctSDraft.blocks.some(b=>b.t==='li'&&b.x==='')"), "Enter turns the block into a bullet and closes the list")
    pg.keyboard.type("نقطة أولى"); pg.keyboard.press("Enter"); pg.keyboard.press("Enter")
    pg.wait_for_timeout(200)
    last = pg.evaluate("ctSDraft.blocks.filter(b=>b.t==='li')")
    ok(len(last) == 1 and last[0]["x"] == "نقطة أولى", "Enter in a bullet continues the list, Enter on an empty bullet leaves it")
    pg.keyboard.type("/"); pg.wait_for_timeout(100); pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    ok(pg.locator(".ct-slash").count() == 0 and pg.evaluate("ctOpenId") == "v1", "Esc closes the block list without closing the card")

    # Backspace at the start of a heading turns it into text
    h_ctx = pg.locator('#ct-panel .ct-bk-h', has_text="Context")
    h_ctx.click(); h_ctx.evaluate("el=>ctFocusAt(el.dataset.ctbk,0)"); pg.keyboard.press("Backspace")
    pg.wait_for_timeout(200)
    hs = pg.evaluate("ctSDraft.blocks.filter(b=>b.t==='h').map(b=>b.x)")
    ok(hs == ["Hook", "Value", "Payoff", "CTA"], f"Backspace at the start of a heading makes it a normal text block ({hs})")
    ok(pg.evaluate("ctSDraft.blocks.some(b=>b.t==='p'&&b.x==='Context')"), "the heading text is kept as text")

    # Handle menu: colour, convert, delete with undo
    row = pg.locator('#ct-panel .ct-brow-h', has_text="Value")
    row.hover()
    row.locator(".ct-grip").click()
    pg.wait_for_timeout(150)
    ok(pg.locator(".ct-pop [data-ctconv]").count() == 6 and pg.locator(".ct-pop [data-ctcolor]").count() == 8, "handle menu: 6 block types and 8 colour choices")
    pg.click('.ct-pop [data-ctcolor$="|blue"]')
    pg.wait_for_timeout(250)
    ok(pg.locator('#ct-panel .ct-bk-h.ct-c-blue').count() == 1 and pg.evaluate("ctSDraft.blocks.find(b=>b.x==='Value').c") == "blue", "colour change applies and is kept in the data")
    pg.locator('#ct-panel .ct-brow-h', has_text="Payoff").hover()
    pg.locator('#ct-panel .ct-brow-h', has_text="Payoff").locator(".ct-grip").click()
    pg.click('.ct-pop [data-ctconv$="|td"]')
    pg.wait_for_timeout(250)
    ok(pg.locator('#ct-panel .ct-brow-td').count() == 1, "convert to a task block")
    pg.click('#ct-panel .ct-brow-td .ct-cb')
    pg.wait_for_timeout(200)
    ok(pg.evaluate("ctSDraft.blocks.find(b=>b.t==='td').d") is True and pg.locator('#ct-panel .ct-brow-td.fin').count() == 1, "ticking a task block marks it done")
    cnt = pg.locator('#ct-panel [data-ctbk]').count()
    pg.locator('#ct-panel .ct-brow-h', has_text="CTA").hover()
    pg.locator('#ct-panel .ct-brow-h', has_text="CTA").locator(".ct-grip").click()
    pg.click('.ct-pop [data-ctbkdel]')
    pg.wait_for_timeout(250)
    ok(pg.locator('#ct-panel [data-ctbk]').count() == cnt - 1, "delete removes the block")
    pg.click("#toast .toast-undo")
    pg.wait_for_timeout(300)
    ok(pg.locator('#ct-panel .ct-bk-h', has_text="CTA").count() == 1, "undo brings the deleted block back")

    # Drag a block by its handle to reorder
    order0 = pg.evaluate("ctSDraft.blocks.map(b=>b.x)")
    src = pg.locator('#ct-panel .ct-brow-h', has_text="CTA")
    src.hover()
    gb = src.locator(".ct-grip").bounding_box()
    first_h = pg.locator('#ct-panel .ct-brow').first.bounding_box()
    pg.mouse.move(gb["x"] + gb["width"] / 2, gb["y"] + gb["height"] / 2)
    pg.mouse.down()
    pg.mouse.move(gb["x"] + gb["width"] / 2, first_h["y"] + 2, steps=10)
    ok(pg.locator("#ct-panel .ct-dropln").count() == 1, "a drop line shows while dragging a block")
    pg.mouse.up()
    pg.wait_for_timeout(300)
    order1 = pg.evaluate("ctSDraft.blocks.map(b=>b.x)")
    ok(order1[0] == "CTA" and sorted(order1) == sorted(order0), f"dragging the handle moves the block to the top ({order1[:2]})")
    pg.wait_for_timeout(1500)
    ok(pg.gh.load_json("videoscripts")["v1"]["blocks"][0]["x"] == "CTA", "the new order is saved")
    pg.click('[data-ctclose="1"]')
    pg.wait_for_timeout(200)

    # An old free-text script (v4) shows as text and bullets
    pg.click('.ct-card[data-vid="v4"]')
    pg.wait_for_timeout(500)
    ok(pg.evaluate("[...document.querySelectorAll('#ct-panel .ct-bk')].map(e=>e.textContent)") == ["أفكار تصوير الفيديو:", "مشهد افتتاحي سريع"] and pg.locator("#ct-panel .ct-brow-li").count() == 1, "old free text shows as text + bullet blocks")
    ok(pg.gh.load_json("videoscripts").get("v4", {}).get("body", "").startswith("أفكار تصوير"), "v4 stays untouched until edited")
    pg.click('[data-ctclose="1"]')
    pg.click('.ct-card[data-vid="v1"]')
    pg.wait_for_timeout(500)

    # Empty fields wait behind "+": only status, type and date show on an unfilled card; views stay hidden until posted or added
    ok(pg.locator("#ct-f-ref").count() == 0 and pg.locator('[data-ctaddf="ref"]').count() == 1, "empty link field is hidden behind a + chip")
    ok(pg.locator("#ct-f-tiktok").count() == 0 and pg.locator('[data-ctaddf="@views"]').count() == 1, "views row is hidden on an unposted video, offered as + chip")
    pg.click('[data-ctaddf="ref"]')
    pg.wait_for_timeout(250)
    ok(pg.locator("#ct-f-ref").is_visible() and pg.evaluate("document.activeElement.id") == "ct-f-ref", "+ chip reveals the field and focuses it")
    ok(pg.evaluate("getComputedStyle(document.querySelector('#ct-f-ref')).textAlign") == "right", "url field is right-aligned (RTL)")
    ok(pg.evaluate("document.querySelector('#ct-f-ref').type") == "text", "url field is a plain text input (not LTR-forced type=url)")
    ok(pg.evaluate("document.querySelector('#ct-f-publishDate').classList.contains('ct-blank')"), "empty date is muted like other empty values")
    pg.click('[data-ctaddf="@views"]')
    pg.wait_for_timeout(250)
    ok(pg.locator(".ct-vrow input").count() == 3, "views row shows the three platform numbers in one line")
    ok(pg.locator('#ct-panel [data-ctmove]').count() == 0, "no «انقل إلى» button in the card (the status field is the menu)")

    # The status and select fields use the app's own menu (no browser select)
    ok(pg.locator("#ct-panel select").count() == 0, "no native select inside the card")
    pg.click('[data-ctselstatus="1"]')
    pg.wait_for_timeout(200)
    ok(pg.locator(".ct-pop [data-ctmoveto]").count() == 6 and pg.locator('.ct-pop [aria-checked="true"]').count() == 1, "status button opens the app menu (6 statuses, current one checked)")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    ok(pg.locator(".ct-pop").count() == 0 and pg.evaluate("ctOpenId") != "", "Esc closes the menu first and keeps the card open")
    pg.click('[data-ctselfield="type"]')
    pg.wait_for_timeout(200)
    ok(pg.locator(".ct-pop [data-ctsetfield]").count() >= 2, "select field opens the app menu with its options")
    pg.click('.ct-pop [data-ctsetfield="type|دراسة حالة"]')
    pg.wait_for_timeout(700)
    ok(pg.evaluate("videos.find(v=>v.id===ctOpenId).f.type") == "دراسة حالة", "choosing from the menu saves the field")
    pg.click('[data-ctselfield="type"]')
    pg.wait_for_timeout(200)
    pg.click('.ct-pop [data-ctsetfield="type|خبرة مونتاج"]')
    pg.wait_for_timeout(700)

    # Expand («كبّرها») is temporary and never saved: outside click / Esc go back to the side panel, X closes the card
    oid = pg.evaluate("ctOpenId")
    pg.click('[data-ctmode="1"]')
    pg.wait_for_timeout(250)
    ok(pg.locator("#ct-ov .ct-modal").is_visible() and pg.locator("#ct-panel").count() == 0, "expand opens centered modal and hides side panel")
    ok(pg.evaluate("LS.getItem('ctCardMode')") is None, "expanded mode is never saved")
    pg.screenshot(path=os.path.join(SHOTS, "content_modal_light.png"))
    pg.click("#ct-ov", position={"x": 8, "y": 8})
    pg.wait_for_timeout(250)
    ok(pg.locator("#ct-panel").is_visible() and pg.locator("#ct-ov").is_hidden() and pg.evaluate("ctOpenId") == oid, "outside click returns to side panel and keeps the card open")
    pg.click('[data-ctmode="1"]')
    pg.wait_for_timeout(250)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(250)
    ok(pg.locator("#ct-panel").is_visible() and pg.evaluate("ctOpenId") == oid, "Esc in the expanded window returns to side panel")
    pg.click('[data-ctmode="1"]')
    pg.wait_for_timeout(250)
    pg.click('#ct-ov [data-ctclose="1"]')
    pg.wait_for_timeout(250)
    ok(pg.evaluate("ctOpenId") == "" and pg.locator("#ct-ov").is_hidden(), "X in the expanded window closes the card")
    pg.click(f'.ct-card[data-vid="{oid}"]')
    pg.wait_for_timeout(250)
    ok(pg.locator("#ct-panel").is_visible() and pg.locator("#ct-ov").is_hidden(), "next time a card opens it is the side panel again (default)")

    # Click on empty space outside the side panel closes it; clicks inside the panel do not
    pg.click("#ct-panel .ct-detail")
    pg.wait_for_timeout(150)
    ok(pg.locator("#ct-panel").is_visible(), "click inside the panel keeps it open")
    pt = pg.evaluate("""(()=>{const keep='.ct-panel,.ct-rz,.ct-pop,.ct-card,.ct-tbl tr,button,a,input,textarea,select,[contenteditable]';
      for(let y=innerHeight-20;y>120;y-=24)for(let x=innerWidth-30;x>500;x-=40){const e=document.elementFromPoint(x,y);if(e&&e.closest('.ct-shell')&&!e.closest(keep))return [x,y]}
      return null})()""")
    ok(pt is not None, "found an empty spot on the board to click")
    pg.mouse.click(pt[0], pt[1])
    pg.wait_for_timeout(250)
    ok(pg.evaluate("ctOpenId") == "" and pg.locator("#ct-panel").count() == 0, "real click on empty space outside the panel closes it (full board visible)")
    pg.click(f'.ct-card[data-vid="{oid}"]')
    pg.wait_for_timeout(250)

    # Drag the panel edge to resize it; width is remembered
    w0 = pg.evaluate("document.getElementById('ct-panel').getBoundingClientRect().width")
    hb = pg.locator("#ct-rz").bounding_box()
    hx, hy = hb["x"] + hb["width"] / 2, hb["y"] + 60
    pg.mouse.move(hx, hy); pg.mouse.down(); pg.mouse.move(hx + 120, hy, steps=6); pg.mouse.up()
    pg.wait_for_timeout(200)
    w1 = pg.evaluate("document.getElementById('ct-panel').getBoundingClientRect().width")
    ok(w1 > w0 + 60, f"dragging the panel edge enlarges it ({w0:.0f} -> {w1:.0f})")
    hb = pg.locator("#ct-rz").bounding_box()
    hx = hb["x"] + hb["width"] / 2
    pg.mouse.move(hx, hy); pg.mouse.down(); pg.mouse.move(hx - 400, hy, steps=6); pg.mouse.up()
    pg.wait_for_timeout(200)
    w2 = pg.evaluate("document.getElementById('ct-panel').getBoundingClientRect().width")
    ok(320 <= w2 < w1, f"dragging back shrinks it but not below the minimum ({w2:.0f})")
    pg.evaluate("ctClose(true)")
    pg.wait_for_timeout(150)
    pg.click(f'.ct-card[data-vid="{oid}"]')
    pg.wait_for_timeout(250)
    w3 = pg.evaluate("document.getElementById('ct-panel').getBoundingClientRect().width")
    ok(abs(w3 - w2) < 2, "panel width is remembered the next time a card opens")
    pg.evaluate("localStorage.removeItem('ctPanelW')")

    # A drag never counts as a click outside: near-miss beside the handle, text selection ending outside, release over the board
    pg.evaluate("ctClose(true)"); pg.wait_for_timeout(150)
    pg.click(f'.ct-card[data-vid="{oid}"]'); pg.wait_for_timeout(250)
    hb = pg.locator("#ct-rz").bounding_box()
    x, y = hb["x"] + hb["width"] + 14, hb["y"] + 200
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 90, y, steps=5); pg.mouse.up(); pg.wait_for_timeout(250)
    ok(pg.evaluate("ctOpenId") == oid, "drag that starts beside the resize handle does not close the panel")
    tb = pg.locator("#ct-title").bounding_box()
    pg.mouse.move(tb["x"] + 20, tb["y"] + 8); pg.mouse.down(); pg.mouse.move(tb["x"] + 600, tb["y"] + 10, steps=8); pg.mouse.up(); pg.wait_for_timeout(250)
    ok(pg.evaluate("ctOpenId") == oid, "selecting text inside the panel and releasing outside does not close it")
    hb = pg.locator("#ct-rz").bounding_box()
    hx, hy = hb["x"] + hb["width"] / 2, hb["y"] + 80
    pg.mouse.move(hx, hy); pg.mouse.down(); pg.mouse.move(700, 400, steps=8); pg.mouse.up(); pg.wait_for_timeout(250)
    ok(pg.evaluate("ctOpenId") == oid, "releasing the resize drag over the board does not close it")
    # grabbing the handle off-centre must not make the panel jump
    hb = pg.locator("#ct-rz").bounding_box()
    gx, gy = hb["x"] + hb["width"] - 3, hb["y"] + 80
    wj0 = pg.evaluate("document.getElementById('ct-panel').getBoundingClientRect().width")
    pg.mouse.move(gx, gy); pg.mouse.down(); pg.mouse.move(gx + 1, gy); pg.mouse.up(); pg.wait_for_timeout(200)
    wj1 = pg.evaluate("document.getElementById('ct-panel').getBoundingClientRect().width")
    ok(abs(wj1 - wj0) <= 2, f"panel does not jump when the drag starts off-centre ({wj0:.0f} -> {wj1:.0f})")
    pg.evaluate("render()"); pg.wait_for_timeout(100)
    pg.mouse.move(hx, hy); pg.mouse.down(); pg.mouse.move(hx + 40, hy, steps=3); pg.evaluate("render()"); pg.mouse.move(hx + 100, hy, steps=3); pg.mouse.up(); pg.wait_for_timeout(250)
    ok(pg.evaluate("ctOpenId") == oid and not pg.evaluate("document.body.classList.contains('ct-resizing')"), "re-render in the middle of a drag keeps the panel and ends the drag")
    pg.evaluate("localStorage.removeItem('ctPanelW')")

    # New video = a blank page like Notion. A template is added only by the «+ قالب» button
    pg.click('.ct-head [data-ctnew=""]')
    pg.wait_for_timeout(900)
    vid_tpl = pg.evaluate("ctOpenId")
    ok(vid_tpl.startswith("v") and pg.locator(".ct-pop").count() == 0, "new video opens straight away (no template menu)")
    ok(pg.locator("#ct-panel [data-ctbk]").count() == 1 and pg.locator("#ct-panel .ct-bk-h").count() == 0, "new video is one empty page, no headings forced on it")
    ok(len(pg.gh.load_json("videoscripts").get(vid_tpl, {}).get("blocks", [])) == 1, "blank video saved with one empty block")
    ok(pg.locator("#ct-panel .ct-solo").count() == 1 and pg.evaluate("getComputedStyle(document.querySelector('#ct-panel .ct-bk'),'::before').content") != "none", "an empty page shows the write-here hint")
    ok(pg.locator("#ct-panel .ct-bk-add").count() == 0 and pg.locator("#ct-panel .ct-tail").count() == 1, "no «بلوك جديد» button, the page itself is the writing area")
    pg.locator("#ct-panel [data-ctbk]").first.fill("سطر أول")
    pg.wait_for_timeout(300)
    pg.locator("#ct-panel .ct-tail").click()
    pg.wait_for_timeout(300)
    ok(pg.locator("#ct-panel [data-ctbk]").count() == 2 and pg.evaluate("(()=>{const p=ctSelPts();return p?ctEd().blocks[p.s.i].id:null})()") == pg.locator("#ct-panel [data-ctbk]").nth(1).get_attribute("data-ctbk"), "click on the empty space under the text opens a new line and focuses it")
    pg.locator("#ct-panel .ct-tail").click()
    pg.wait_for_timeout(300)
    ok(pg.locator("#ct-panel [data-ctbk]").count() == 2, "click on the empty space again does not pile up empty lines")

    # One template = one press applies it, under what is already written. A page that already has headings has no template button, so templates never stack.
    ok(pg.locator('#ct-panel .ct-chip[data-ctapply="full"]').count() == 1 and pg.locator('#ct-panel [data-cttplmenu]').count() == 0 and pg.locator('#ct-panel [data-cttpledit]').count() == 1, "with one template the button applies it directly (no list), and a pen edits templates")
    ok(pg.evaluate("ctCfg().templates.map(t=>t.name)") == ["السكريبت الكامل"], "only the full script template ships by default")
    pg.click('#ct-panel .ct-chip[data-ctapply="full"]')
    pg.wait_for_timeout(900)
    tb = pg.gh.load_json("videoscripts").get(vid_tpl, {})
    ok([b["x"] for b in tb.get("blocks", []) if b["t"] == "h"] == ["Hook", "Context", "Value", "Payoff", "CTA"] and tb["blocks"][0]["x"] == "سطر أول" and "mode" not in tb, "the template is added after the text, nothing is removed")
    ok(pg.locator("#ct-panel .ct-bk-h").count() == 5 and pg.locator("#ct-panel [data-ctbk]").first.inner_text() == "سطر أول", "the added template shows in the card under the text")
    ok(pg.evaluate("(()=>{const p=ctSelPts(),b=ctEd().blocks;return !!p&&b[p.s.i].t==='p'&&b[p.s.i].x===''&&b[p.s.i-1].x==='Hook'})()"), "the cursor lands under the first heading, ready to write")
    ok(pg.locator("#ct-panel [data-ctapply]").count() == 0 and pg.locator("#ct-panel [data-cttplmenu]").count() == 0, "once the template is on the page its button is gone (no stacking)")
    pg.click("#toast .toast-undo")
    pg.wait_for_timeout(300)
    ok(pg.locator("#ct-panel .ct-bk-h").count() == 0 and pg.evaluate("ctSDraft.blocks[0].x") == "سطر أول" and pg.locator('#ct-panel .ct-chip[data-ctapply="full"]').count() == 1, "undo takes the template out and brings the button back")
    pg.click('#ct-panel .ct-chip[data-ctapply="full"]')
    pg.wait_for_timeout(900)

    pg.click('.ct-col[data-ctcol="script"] [data-ctnew="script"]')
    pg.wait_for_timeout(900)
    vid_free = pg.evaluate("ctOpenId")
    ok(vid_free != vid_tpl and pg.locator("#ct-panel [data-ctbk]").count() == 1, "column + opens an empty page")
    ok(pg.gh.load_json("videos")[vid_free]["status"] == "script", "column + creates video in that column status")

    # Template editor: reached from the pen. Edits never change videos that already got the template
    pg.click('#ct-panel [data-cttpledit="1"]')
    pg.wait_for_timeout(400)
    ok(pg.locator('#ct-panel .ct-detail[data-ctopen="@tpl"]').is_visible() and pg.locator("#ct-panel .ct-notice").is_visible(), "template editor opens in the side panel with its notice")
    ok(pg.locator("#ct-panel [data-cttpl]").count() == 1 and pg.locator("#ct-panel .ct-badge").count() == 0 and pg.locator("#ct-panel [data-cttpldef]").count() == 0, "template list shows the one template, no «default» any more")
    pg.locator("#ct-panel .ct-bk-h", has_text="CTA").fill("اتبع واشترك")
    pg.fill("#ct-tplname", "هوك كامل")
    pg.wait_for_timeout(4800)
    cfg_saved = pg.gh.load_json("config").get("content", {})
    tpl0 = [t for t in cfg_saved.get("templates", []) if t["id"] == "full"]
    ok(bool(tpl0) and tpl0[0]["name"] == "هوك كامل" and any(b["x"] == "اتبع واشترك" for b in tpl0[0]["blocks"]), "template name and blocks are saved in config/content " + str([(t["id"], t["name"], [b["x"] for b in t["blocks"] if b["t"] == "h"]) for t in cfg_saved.get("templates", [])]))
    ok(any(b["x"] == "CTA" for b in pg.gh.load_json("videoscripts")[vid_tpl]["blocks"]), "videos that got the template before are not changed")
    # add / copy / delete
    pg.click('[data-cttpladd="1"]')
    pg.wait_for_timeout(500)
    ok(pg.locator("#ct-panel [data-cttpl]").count() == 2 and pg.locator("#ct-tplname").input_value() == "قالب جديد", "new template is added and selected")
    pg.click('[data-cttplcopy="1"]')
    pg.wait_for_timeout(500)
    ok(pg.locator("#ct-panel [data-cttpl]").count() == 3 and "(نسخة)" in pg.locator("#ct-tplname").input_value(), "copy makes a new template named «(نسخة)»")
    pg.click('[data-cttpldel="1"]')
    pg.wait_for_timeout(500)
    ok(pg.locator("#ct-panel [data-cttpl]").count() == 2, "delete removes the selected template")
    pg.click("#toast .toast-undo")
    pg.wait_for_timeout(500)
    ok(pg.locator("#ct-panel [data-cttpl]").count() == 3, "undo brings the deleted template back")
    pg.click('#ct-panel [data-cttpl="full"]')
    pg.wait_for_timeout(300)
    pg.click('[data-ctclose="1"]')
    pg.wait_for_timeout(200)
    ok(pg.evaluate("ctOpenId") == "", "closing the template editor closes the panel")
    # the edited template is what gets added next time
    pg.click('.ct-head [data-ctnew=""]')
    pg.wait_for_timeout(900)
    ok(pg.locator('#ct-panel [data-cttplmenu="1"]').count() == 1 and pg.locator('#ct-panel .ct-chip[data-ctapply]').count() == 0, "with several templates the button opens a list")
    pg.click('#ct-panel [data-cttplmenu="1"]')
    pg.wait_for_timeout(150)
    ok(pg.locator('.ct-pop [data-ctapply]').count() == 3 and pg.locator('.ct-pop [data-cttpledit]').count() == 1, "the list shows the templates and «تعديل القوالب»")
    pg.click('.ct-pop [data-ctapply="full"]')
    pg.wait_for_timeout(900)
    ok(pg.locator("#ct-panel .ct-bk-h", has_text="اتبع واشترك").count() == 1, "the edited template is what «+ قالب» adds")

    # ===== The script is ONE writing area: select all, drag over lines, copy, cut, paste work like Notion =====
    pg.click('.ct-head [data-ctnew=""]')
    pg.wait_for_timeout(900)
    pg.evaluate("window.__cp=null;['copy','cut'].forEach(t=>document.addEventListener(t,e=>{window.__cp=e.clipboardData.getData('text/plain')}))")
    pg.locator("#ct-panel [data-ctbk]").first.click()
    L5 = ["السطر الأول من النص", "السطر التاني فيه كلام", "السطر التالت", "السطر الرابع", "السطر الخامس والأخير"]
    for i, line in enumerate(L5):
        pg.keyboard.type(line)
        if i < 4: pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    ok(pg.locator("#ct-panel [data-ctbk]").count() == 5 and pg.evaluate("ctSDraft.blocks.map(b=>b.x)") == L5, "five lines typed and kept as five blocks")
    ok(pg.evaluate("document.getElementById('ct-blocks').getAttribute('contenteditable')") == "true" and pg.locator("#ct-panel [data-ctbk][contenteditable]").count() == 0, "one editable area, lines are not separate editors")
    sel = lambda: pg.evaluate("getSelection().toString()")
    pg.keyboard.press("ControlOrMeta+a")
    ok(sel().strip() == L5[4], "Cmd+A once selects the line you are in")
    pg.keyboard.press("ControlOrMeta+a")
    ok(sel().replace("\n\n", "\n").strip().split("\n") == L5, "Cmd+A twice selects the whole script: " + repr(sel()))
    pg.keyboard.press("ControlOrMeta+c")
    ok(pg.evaluate("window.__cp") == "\n".join(L5), "copying everything gives clean text with a line break between lines: " + repr(pg.evaluate("window.__cp")))
    # drag over lines 2..4 and copy them (press the mouse outside the old selection, as a drag that starts inside it moves the text)
    pg.evaluate("ctFocusAt(ctSDraft.blocks[0].id,0)")
    bx = pg.locator("#ct-panel [data-ctbk]")
    r2, r4 = bx.nth(1).bounding_box(), bx.nth(3).bounding_box()
    pg.mouse.move(r2["x"] + r2["width"] - 3, r2["y"] + r2["height"] / 2); pg.mouse.down()
    pg.mouse.move(r4["x"] + 3, r4["y"] + r4["height"] / 2, steps=10); pg.mouse.up()
    pg.keyboard.press("ControlOrMeta+c")
    ok(pg.evaluate("window.__cp") == "\n".join(L5[1:4]), "dragging over 3 lines and copying gives those 3 lines: " + repr(pg.evaluate("window.__cp")))
    # Shift+arrow crosses lines
    bx.nth(0).click(); pg.evaluate("ctFocusAt(ctSDraft.blocks[0].id,0)")
    for _ in range(2): pg.keyboard.press("Shift+ArrowDown")
    ok(L5[0] in sel() and L5[1][:3] in sel(), "Shift+Down extends the selection over the next lines")
    # part of a line to part of another line
    pg.evaluate("""(()=>{const bs=[...document.querySelectorAll('#ct-blocks [data-ctbk]')],a=bs[1].firstChild,z=bs[3].firstChild,r=document.createRange();r.setStart(a,6);r.setEnd(z,5);const s=getSelection();s.removeAllRanges();s.addRange(r)})()""")
    pg.keyboard.press("ControlOrMeta+c")
    ok(pg.evaluate("window.__cp") == L5[1][6:] + "\n" + L5[2] + "\n" + L5[3][:5], "copy from the middle of one line to the middle of another: " + repr(pg.evaluate("window.__cp")))
    # typing over a selection that spans lines replaces it and joins the lines
    pg.keyboard.type("X")
    pg.wait_for_timeout(200)
    ok(pg.evaluate("ctSDraft.blocks.map(b=>b.x)") == [L5[0], L5[1][:6] + "X" + L5[3][5:], L5[4]], "typing over a selection across lines joins them: " + str(pg.evaluate("ctSDraft.blocks.map(b=>b.x)")))
    pg.evaluate("ctSDraft.blocks.splice(0,ctSDraft.blocks.length,...%s.map(x=>({id:ctBid(),t:'p',x})));ctRenderBlocks(null)" % json.dumps(L5, ensure_ascii=False))
    # delete lines 2..4 with Backspace
    bx = pg.locator("#ct-panel [data-ctbk]")
    r2, r4 = bx.nth(1).bounding_box(), bx.nth(3).bounding_box()
    pg.mouse.move(r2["x"] + r2["width"] - 3, r2["y"] + r2["height"] / 2); pg.mouse.down()
    pg.mouse.move(r4["x"] + 3, r4["y"] + r4["height"] / 2, steps=10); pg.mouse.up()
    pg.keyboard.press("Backspace")
    pg.wait_for_timeout(200)
    ok(pg.evaluate("ctSDraft.blocks.map(b=>b.x)") == [L5[0], "", L5[4]] or pg.evaluate("ctSDraft.blocks.map(b=>b.x)") == [L5[0], L5[4]], "Backspace on 3 selected lines removes them: " + str(pg.evaluate("ctSDraft.blocks.map(b=>b.x)")))
    # cut and paste back as several lines
    pg.evaluate("ctSDraft.blocks.splice(0,ctSDraft.blocks.length,...%s.map(x=>({id:ctBid(),t:'p',x})));ctRenderBlocks(null)" % json.dumps(L5, ensure_ascii=False))
    pg.evaluate("""(()=>{const bs=[...document.querySelectorAll('#ct-blocks [data-ctbk]')],r=document.createRange();r.setStart(bs[1].firstChild,0);r.setEnd(bs[2].firstChild,bs[2].textContent.length);document.getElementById('ct-blocks').focus();const s=getSelection();s.removeAllRanges();s.addRange(r)})()""")
    pg.keyboard.press("ControlOrMeta+x")
    pg.wait_for_timeout(200)
    ok(pg.evaluate("window.__cp") == L5[1] + "\n" + L5[2] and pg.evaluate("ctSDraft.blocks.map(b=>b.x)") == [L5[0], "", L5[3], L5[4]], "cut takes the selected lines out and puts them on the clipboard: " + str(pg.evaluate("ctSDraft.blocks.map(b=>b.x)")))
    pg.evaluate("ctFocusAt(ctSDraft.blocks[1].id,0)")
    pg.evaluate("""(t)=>{const dt=new DataTransfer();dt.setData('text/plain',t);document.getElementById('ct-blocks').dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))}""", "أول\n\nثالث")
    pg.wait_for_timeout(200)
    ok(pg.evaluate("ctSDraft.blocks.map(b=>b.x).slice(1,4)") == ["أول", "", "ثالث"], "pasting several lines makes several blocks, empty line kept: " + str(pg.evaluate("ctSDraft.blocks.map(b=>b.x)")))
    # long page: the selection still works after scrolling
    pg.evaluate("ctSDraft.blocks.splice(0,ctSDraft.blocks.length,...Array.from({length:40},(_,k)=>({id:ctBid(),t:'p',x:'سطر رقم '+k})));ctRenderBlocks(null)")
    pg.locator("#ct-panel").evaluate("el=>el.scrollTop=el.scrollHeight")
    pg.wait_for_timeout(150)
    bx = pg.locator("#ct-panel [data-ctbk]")
    ra, rb = bx.nth(36).bounding_box(), bx.nth(38).bounding_box()
    pg.mouse.move(ra["x"] + ra["width"] - 3, ra["y"] + ra["height"] / 2); pg.mouse.down()
    pg.mouse.move(rb["x"] + 3, rb["y"] + rb["height"] / 2, steps=8); pg.mouse.up()
    pg.keyboard.press("ControlOrMeta+c")
    ok(pg.evaluate("window.__cp") == "سطر رقم 36\nسطر رقم 37\nسطر رقم 38", "selecting after the panel scrolled still works: " + repr(pg.evaluate("window.__cp")))
    # an emptied line keeps its full width and its hint stays on one line (a class-name clash once shrank it to 28px and the hint spilled over the next heading)
    pg.evaluate("ctSDraft.blocks.splice(0,ctSDraft.blocks.length,{id:ctBid(),t:'h',x:'Hook',c:'green'},{id:ctBid(),t:'p',x:''},{id:ctBid(),t:'h',x:'Context',c:'green'});ctRenderBlocks(null)")
    pg.locator("#ct-panel [data-ctbk]").nth(1).click(); pg.keyboard.type("abc")
    for _ in range(3): pg.keyboard.press("Backspace")
    pg.wait_for_timeout(150)
    g = pg.evaluate("(()=>{const bs=[...document.querySelectorAll('#ct-blocks [data-ctbk]')],r=bs[1].getBoundingClientRect(),row=bs[1].closest('.ct-brow').getBoundingClientRect(),nx=bs[2].closest('.ct-brow').getBoundingClientRect();return {w:r.width,roww:row.width,h:r.height,over:r.bottom>nx.top+1,cls:bs[1].className}})()")
    ok(g["w"] > g["roww"] * 0.8 and g["h"] < 60 and not g["over"], "an emptied line keeps its width and its hint does not spill over the next block: " + str(g))
    # no rich formatting sneaks in
    pg.evaluate("ctFocusAt(ctSDraft.blocks[0].id,3)")
    pg.keyboard.press("ControlOrMeta+b")
    pg.keyboard.type("ز")
    ok(pg.locator("#ct-blocks b, #ct-blocks i, #ct-blocks u, #ct-blocks span[style], #ct-blocks font").count() == 0, "Cmd+B / I / U do not add formatting")
    # the handle, bullet and checkbox are not part of the text that is selected or copied
    pg.evaluate("ctSDraft.blocks.splice(0,ctSDraft.blocks.length,{id:ctBid(),t:'li',x:'نقطة'},{id:ctBid(),t:'td',x:'مهمة'},{id:ctBid(),t:'p',x:'نص'});ctRenderBlocks(null)")
    pg.locator("#ct-panel [data-ctbk]").first.click(); pg.keyboard.press("ControlOrMeta+a"); pg.keyboard.press("ControlOrMeta+a"); pg.keyboard.press("ControlOrMeta+c")
    ok(pg.evaluate("window.__cp") == "نقطة\nمهمة\nنص", "copy leaves out the handle, bullet and checkbox: " + repr(pg.evaluate("window.__cp")))
    pg.keyboard.press("Escape")

    # «حطه في النهارده» hidden on Posted (done)
    pg.click('.ct-card[data-vid="v6"]')
    pg.wait_for_timeout(200)
    ok(pg.locator('[data-cttoday="v6"]').count() == 0, "Add-to-Today button hidden in Posted")

    # «حطه في النهارده» on To Film (v4): creates task with right title & kind, does not duplicate
    pg.click('.ct-card[data-vid="v4"]')
    pg.wait_for_timeout(250)
    n_tasks_before = pg.evaluate("tasks.length")
    pg.click('[data-cttoday="v4"]')
    pg.wait_for_timeout(900)
    created_t = pg.evaluate("tasks.find(t=>t.videoId==='v4'&&t.status!=='done')")
    ok(created_t is not None and created_t["title"] == "صوّر: كل كلمة = دليل بصري" and created_t["area"] == "content" and created_t["kind"] == "shoot" and created_t["planDate"] == pg.evaluate("today()"), f"Add-to-Today created right task: {created_t}")
    ok(pg.get_attribute('[data-cttoday="v4"]', "aria-pressed") == "true" and "في النهارده" in pg.locator('[data-cttoday="v4"]').inner_text(), "button shows pressed state «في النهارده» after adding")
    # Second click takes it out of today (same task, no duplicate); third click puts it back (also the postponed case)
    pg.click('[data-cttoday="v4"]')
    pg.wait_for_timeout(700)
    t2 = pg.evaluate("tasks.find(t=>t.videoId==='v4'&&t.status!=='done')")
    ok(t2["planDate"] == "" and pg.evaluate("tasks.length") == n_tasks_before + 1, "second click removes it from today without duplicating")
    ok(pg.get_attribute('[data-cttoday="v4"]', "aria-pressed") == "false" and "حطه في النهارده" in pg.locator('[data-cttoday="v4"]').inner_text(), "button goes back to «حطه في النهارده»")
    pg.click('[data-cttoday="v4"]')
    pg.wait_for_timeout(700)
    t3 = pg.evaluate("tasks.find(t=>t.videoId==='v4'&&t.status!=='done')")
    ok(t3["planDate"] == pg.evaluate("today()") and t3["id"] == created_t["id"] and pg.evaluate("tasks.length") == n_tasks_before + 1, "third click puts the same task back in today (no new task)")
    # A task postponed from the Today list (أجّل sets planDate empty) can be re-added from the card
    pg.evaluate("write(%r,{planDate:''})" % created_t["id"])
    pg.wait_for_timeout(500)
    pg.click('[data-cttoday="v4"]')
    pg.wait_for_timeout(700)
    ok(pg.evaluate("tasks.find(t=>t.id==='%s').planDate" % created_t["id"]) == pg.evaluate("today()"), "task postponed from Today can be re-added from the card")

    # Completing that task shows persistent ctAsk toast that NEVER auto-moves or auto-dismisses
    tid = created_t["id"]
    pg.tab("today")
    pg.wait_for_timeout(250)
    pg.click(f'[data-toggle="{tid}"]')
    pg.wait_for_timeout(400)
    ok(pg.locator("#ct-ask").is_visible() and "To Edit" in pg.locator("#ct-ask").inner_text(), "completing video task shows ctAsk for next status")
    # Wait 3 seconds — toast must stay open and video must NOT move on its own!
    pg.wait_for_timeout(3000)
    ok(pg.locator("#ct-ask").is_visible(), "ctAsk stays open after 3s (never auto-dismisses)")
    ok(pg.evaluate("videos.find(v=>v.id==='v4').status") == "film", "video does NOT move automatically")
    # Now click «نقل» -> moves video to edit
    pg.click('#ct-ask [data-ctask="0"]')
    pg.wait_for_timeout(900)
    ok(pg.locator("#ct-ask").is_hidden(), "ctAsk closes after user choice")
    ok(pg.gh.load_json("videos")["v4"]["status"] == "edit", "clicking move button transitions video to To Edit")

    # Task for last-status video (if exists) must NOT show ctAsk
    pg.evaluate("""(async()=>{
      await write('t_done_vid',{title:'انشر: تست',area:'content',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null,videoId:'v6'},true);
      await applyDone(tasks.find(x=>x.id==='t_done_vid'),true);
    })()""")
    pg.wait_for_timeout(400)
    ok(pg.locator("#ct-ask").is_hidden(), "completing task for last-status video shows no ctAsk")

    # Table view & filters & sorting
    pg.tab("content")
    pg.wait_for_timeout(200)
    pg.click('[data-ctview="table"]')
    pg.wait_for_timeout(200)
    ok(pg.locator(".ct-tbl tbody tr").count() == pg.evaluate("videos.length"), "table lists all videos")
    pg.screenshot(path=os.path.join(SHOTS, "content_table_light.png"))
    # Filter by select field (النوع = دراسة حالة)
    pg.click('[data-ctffield="type"]')
    pg.wait_for_timeout(150)
    pg.click('[data-ctffset="type|دراسة حالة"]')
    pg.wait_for_timeout(200)
    ok(pg.locator(".ct-tbl tbody tr").count() == 1 and "5000" in pg.locator(".ct-tbl tbody tr").first.inner_text(), "select field filter narrows table rows")
    pg.click('[data-ctclearf="1"]')
    pg.wait_for_timeout(150)
    # Sort by title
    pg.click('[data-ctsort="title"]')
    pg.wait_for_timeout(150)
    ok(pg.locator('.ct-th-btn.on[data-ctsort="title"]').count() == 1, "table sorts on header click")
    pg.click('[data-ctview="board"]')
    pg.wait_for_timeout(200)

    # Delete video -> goes to trash with kind:"video" + script, restore from Settings brings both back
    pg.click('.ct-card[data-vid="v4"]')
    pg.wait_for_timeout(300)
    pg.click('[data-ctdel="v4"]')
    pg.wait_for_timeout(1100)
    ok("v4" not in pg.gh.load_json("videos"), "deleted video removed from videos.json")
    ok("v4" not in pg.gh.load_json("videoscripts"), "deleted video script removed from videoscripts.json")
    tr_docs = pg.gh.load_json("trash")
    v4_tr = [d for d in tr_docs.values() if d.get("kind") == "video" and d.get("id") == "v4"]
    ok(len(v4_tr) == 1 and v4_tr[0]["data"]["_script"]["body"].startswith("أفكار تصوير"), "trash entry has kind=video with script inside data")
    pg.tab("settings")
    pg.wait_for_timeout(300)
    ok("فيديو" in pg.locator(".trash-row").first.inner_text(), "Settings trash lists deleted item as فيديو")
    pg.click(".trash-row [data-restore]")
    pg.wait_for_timeout(1100)
    ok("v4" in pg.gh.load_json("videos"), "restore brings video back to videos.json")
    ok(pg.gh.load_json("videoscripts").get("v4", {}).get("body", "").startswith("أفكار تصوير"), "restore brings videoscript back to videoscripts.json")


# ==================== 2. Custom config/content (data-driven UI) ====================
CUSTOM_CFG = {
    "statuses": [
        {"id": "backlog", "name": "أفكار خام"},
        {"id": "writing", "name": "كتابة"},
        {"id": "live", "name": "منشور"},
    ],
    "fields": [
        {"id": "channel", "label": "القناة", "type": "select", "options": ["بودكاست", "شورتس"]},
        {"id": "goDate", "label": "ميعاد النزول", "type": "date"},
        {"id": "reach", "label": "وصول", "type": "number", "views": True},
        {"id": "sponsor", "label": "الراعي", "type": "text"},
    ],
    "sections": [
        {"id": "intro", "name": "مقدمة"},
        {"id": "core", "name": "الموضوع"},
        {"id": "outro", "name": "خاتمة"},
    ],
    "taskVerbs": {"backlog": "جهّز فكرة", "writing": "اكتب الحلقة"},
    "taskKinds": {"backlog": "script", "writing": "script"},
}
CUSTOM_VIDEOS = {
    "vc1": {"title": "حلقة 1", "status": "backlog", "order": 1, "f": {"channel": "بودكاست", "goDate": "2026-12-10", "reach": 2500, "sponsor": "شركة س"}, "createdAt": 1700000010000, "updatedAt": 1700000010000},
    "vc2": {"title": "حلقة 2", "status": "live", "order": 1, "f": {"channel": "شورتس"}, "createdAt": 1700000011000, "updatedAt": 1700000011000},
}

with page(1440, 900, scheme="light") as pg:
    pg.set_default_timeout(5000)
    seed_content(pg, CUSTOM_VIDEOS, {"vc1": {"mode": "sections", "sections": {"intro": "نص المقدمة", "outro": "- نقطة ختام"}, "body": "", "at": 1700000020000}}, CUSTOM_CFG)
    pg.tab("content")
    pg.wait_for_timeout(300)
    col_names = pg.evaluate("[...document.querySelectorAll('.ct-col .ct-cname')].map(e=>e.textContent)")
    ok(col_names == ["أفكار خام", "كتابة", "منشور"], f"custom config renders custom statuses: {col_names}")
    ok(pg.locator('[data-ctffield="channel"]').is_visible(), "custom select field generates filter chip")
    card_txt = pg.locator('.ct-card[data-vid="vc1"]').inner_text()
    ok("بودكاست" in card_txt and "2.5K مشاهدة" in card_txt, f"board card uses custom select & views fields: {card_txt}")
    pg.click('.ct-card[data-vid="vc1"]')
    pg.wait_for_timeout(400)
    sec_labels = pg.evaluate("[...document.querySelectorAll('#ct-panel .ct-bk-h')].map(e=>e.textContent)")
    ok(sec_labels == ["مقدمة", "الموضوع", "خاتمة"], f"custom sections rendered as heading blocks in an old script: {sec_labels}")
    ok(pg.evaluate("[...document.querySelectorAll('#ct-panel .ct-bk')].map(e=>e.textContent).includes('نص المقدمة')") and pg.locator("#ct-panel .ct-brow-li").count() == 1, "custom section text and «- » lines convert to text and bullet blocks")
    ok(pg.evaluate("ctCfg().templates[0].blocks.filter(b=>b.t==='h').map(b=>b.x)") == ["مقدمة", "الموضوع", "خاتمة"], "old custom sections become the default template")
    ok("جهّز فكرة" in pg.locator('[data-cttoday="vc1"]').inner_text(), "custom taskVerb shown on Today button")
    pg.click('.ct-card[data-vid="vc2"]')
    pg.wait_for_timeout(200)
    ok(pg.locator('[data-cttoday="vc2"]').count() == 0, "custom status without taskVerb hides Today button")
    pg.click('[data-ctclose="1"]')
    pg.click('[data-ctview="table"]')
    pg.wait_for_timeout(200)
    ths = pg.evaluate("[...document.querySelectorAll('.ct-tbl th button')].map(b=>b.textContent.trim())")
    ok(ths == ["العنوان", "الحالة", "القناة", "ميعاد النزول", "وصول", "الراعي"], f"table columns follow custom config order: {ths}")


# ==================== 3. Dark mode 1440 ====================
with page(1440, 900, scheme="dark") as pg:
    pg.set_default_timeout(5000)
    seed_content(pg, SEED_VIDEOS, SEED_SCRIPTS)
    pg.tab("content")
    pg.wait_for_timeout(300)
    pg.click('.ct-card[data-vid="v1"]')
    pg.wait_for_timeout(500)
    bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    ok(bg != "rgb(251, 248, 241)", f"dark mode active ({bg})")
    pg.screenshot(path=os.path.join(SHOTS, "content_board_dark.png"))


# ==================== 4. Mobile 400x900 ====================
with page(400, 900, scheme="light") as pg:
    pg.set_default_timeout(5000)
    seed_content(pg, SEED_VIDEOS, SEED_SCRIPTS)
    pg.tab("content")
    pg.wait_for_timeout(300)
    overflow = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2")
    ok(not overflow, "mobile 400px has no page-level horizontal overflow (board scrolls inside)")
    pg.screenshot(path=os.path.join(SHOTS, "content_mobile_board.png"))
    pg.click('.ct-card[data-vid="v1"]')
    pg.wait_for_timeout(500)
    ok(pg.locator("#ct-ov .ct-modal.ct-full").is_visible(), "mobile opens card as full page")
    pg.screenshot(path=os.path.join(SHOTS, "content_mobile_card.png"))
    pg.click('[data-ctclose="1"]')
    pg.wait_for_timeout(200)
    ok(pg.locator("#ct-ov").is_hidden(), "mobile close button closes full-page card")

done()
