from harness import *
with page() as pg:
    pg.tab("all"); pg.click('#chips [data-area="side"]'); pg.click('[data-expand="pj-site"]'); pg.wait_for_timeout(100)
    subs=pg.evaluate("subsOf('pj-site').map(s=>[s.id,s.status])"); print(subs)
    sid=[i for i,st in subs if st!="done"][0]
    pg.click(f'.sub [data-edit="{sid}"]'); pg.wait_for_timeout(100)
    ok(pg.is_visible("#ed-promote"),"subtask editor has the button")
    pg.screenshot(path=S+"/promote.png")
    pg.click("#ed-promote"); pg.wait_for_timeout(1500)
    t=pg.gh.load_json("tasks")[sid]; ok(t["parentId"]=="" and t["splitFrom"]=="pj-site" and "كان تاسك فرعي" in t["notes"],"became a main task")
    pg.click('.task [data-edit="pj-site"]'); pg.wait_for_timeout(100); ok(not pg.is_visible("#ed-promote"),"main task editor has no button")
done()
