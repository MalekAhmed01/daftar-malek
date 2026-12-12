from harness import *
with page(1100,900) as pg:
    pg.evaluate("""(async()=>{const m=(id,t,c)=>write(id,{title:t,area:'work',kind:'',pri:'red',client:c,stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null},true);
      await m('wt1','مهمة شركة ١','');await m('wt2','مهمة خاصة ١','عميل ص')})()""")
    pg.wait_for_timeout(300)
    pg.evaluate("goView('area:work')"); pg.wait_for_timeout(200)
    txt=pg.inner_text("#view")
    ok("+ شغل الشركة" in txt and "+ شغل خاص" in txt,"no tabs yet: presets offered")
    pg.click('[data-wtpre="شغل الشركة"]'); pg.wait_for_timeout(300)
    pg.click('[data-wtadd="1"]'); pg.fill("#wt-name","شغل خاص"); pg.press("#wt-name","Enter"); pg.wait_for_timeout(300)
    ks=pg.evaluate("KINDS.work.map(k=>k[1])")
    ok(ks==["شغل الشركة","شغل خاص"],f"two tabs saved: {ks}")
    ok(pg.evaluate("areaCfg.kinds.work.length")==2,"tabs persisted in config/areas")
    tabs=pg.locator(".wt-tab").all_inner_texts()
    ok(any("الكل" in t for t in tabs) and any("شغل الشركة" in t for t in tabs) and any("من غير تاب" in t for t in tabs),f"tab strip: {tabs}")
    # a task added while a tab is active gets that kind
    pg.fill("#qa-title","تاسك جديد من التاب"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(400)
    k=pg.evaluate("(tasks.find(t=>t.title==='تاسك جديد من التاب')||{}).kind")
    ok(k==pg.evaluate("KINDS.work[1][0]"),"new task lands in the active tab")
    ok("تاسك جديد من التاب" in pg.inner_text("#view"),"and shows in that tab")
    # filtering
    pg.click('[data-wtk=""]'); pg.wait_for_timeout(150)
    ok("مهمة شركة ١" in pg.inner_text("#view"),"الكل shows everything")
    pg.click('[data-wtk="__none"]'); pg.wait_for_timeout(150)
    ok("مهمة شركة ١" in pg.inner_text("#view") and "تاسك جديد من التاب" not in pg.inner_text("#view"),"من غير تاب shows only unassigned")
    # move a task into a tab from the editor kind field
    k0=pg.evaluate("KINDS.work[0][0]")
    pg.evaluate(f"write('wt1',{{kind:'{k0}'}})"); pg.wait_for_timeout(200)
    pg.click(f'[data-wtk="{k0}"]'); pg.wait_for_timeout(150)
    ok("مهمة شركة ١" in pg.inner_text("#view"),"task moved to a tab shows in it")
    pg.screenshot(path=S+"/worktabs.png",full_page=True)
    # other areas unchanged
    pg.evaluate("goView('area:content')"); pg.wait_for_timeout(150)
    ok(pg.locator(".wt-tabs").count()==0,"other areas have no work tabs")
    # settings now allow types on work
    pg.tab("settings"); pg.wait_for_timeout(200)
    ok(pg.locator('[data-skind^="work|"]').count()==2,"settings list the work tabs as editable types")
    # --- type picker in the editor ---
    pg.evaluate("goView('area:work')"); pg.wait_for_timeout(150)
    r=pg.evaluate("""async()=>{openEditor(tasks.find(x=>x.id==='wt2'));await new Promise(r=>setTimeout(r,300));
      const sel=document.querySelector('#f-kind');return {vis:!!sel.offsetParent,opts:[...sel.options].map(o=>o.value)}}""")
    ok(r["vis"] and "__new" in r["opts"],f"editor shows type picker on work: {r['opts']}")
    pg.select_option("#f-kind","__new"); pg.wait_for_timeout(100)
    ok(pg.locator("#f-kindnew").is_visible(),"+ نوع جديد shows the name field")
    pg.fill("#f-kindnew","مستقل"); pg.press("#f-kindnew","Enter"); pg.wait_for_timeout(400)
    kn=pg.evaluate("KINDS.work.map(k=>k[1])")
    ok("مستقل" in kn,f"new type created from editor: {kn}")
    ok(pg.evaluate("document.querySelector('#f-kind').selectedOptions[0].text")=="مستقل","new type selected in editor")
    pg.evaluate("edSave(true)"); pg.wait_for_timeout(700)
    kk=pg.evaluate("(tasks.find(x=>x.id==='wt2')||{}).kind"); kid=pg.evaluate("(KINDS.work.find(k=>k[1]==='مستقل')||[])[0]")
    ok(kk==kid and kk,"work task keeps its type on save")
    pg.evaluate("closeEditor()"); pg.wait_for_timeout(300)
    # --- quick-add type menu ---
    pg.evaluate("goView('area:work')"); pg.wait_for_timeout(200)
    ok(pg.locator("#qa-kindbtn").count()==1,"quick-add has the type button")
    pg.click("#qa-kindbtn"); pg.wait_for_timeout(150)
    ok(pg.locator('[data-qakind="__new"]').count()==1,"type menu offers + نوع جديد")
    pg.click('[data-qakind="__new"]'); pg.wait_for_timeout(200)
    pg.fill("#qa-kindnew","تجريبي"); pg.press("#qa-kindnew","Enter"); pg.wait_for_timeout(400)
    ok(pg.evaluate("KINDS.work.some(k=>k[1]==='تجريبي')"),"quick-add created a new type")
    pg.fill("#qa-title","تاسك بنوع جديد"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(400)
    kk=pg.evaluate("(tasks.find(x=>x.title==='تاسك بنوع جديد')||{}).kind"); kid=pg.evaluate("(KINDS.work.find(k=>k[1]==='تجريبي')||[])[0]")
    ok(kk==kid and kk,"quick-add task got the new type")
    pg.screenshot(path=S+"/worktabs_qa.png")
    # --- side projects (area study/content) also get the picker ---
    pg.evaluate("goView('area:content')"); pg.wait_for_timeout(200)
    r=pg.evaluate("""async()=>{openEditor(null);await new Promise(r=>setTimeout(r,300));document.querySelector('#f-area').value='content';document.querySelector('#f-area').dispatchEvent(new Event('change',{bubbles:true}));
      return [...document.querySelector('#f-kind').options].map(o=>o.value)}""")
    ok("__new" in r,f"content editor also offers new type: {r}")
    pg.evaluate("closeEditor()")
with page(390,844) as pg:
    pg.evaluate("goView('area:work')"); pg.wait_for_timeout(200); pg.screenshot(path=S+"/worktabs_m.png")
done()
