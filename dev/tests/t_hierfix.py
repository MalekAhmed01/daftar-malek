from harness import *
# 30 Nov 2026: Jira study fixes (v3parts/zzzzzzzzzzzzzzzzzz_hierfix.py)
with page(1440,900) as pg:
    pg.set_default_timeout(5000)
    pg.wait_for_timeout(500)
    def mk(id,extra="",st="open",title="x",area="side"):
        return f"await write('{id}',{{title:'{title}',area:'{area}',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'{st}',planDate:'',createdAt:Date.now(),doneAt:{'Date.now()' if st=='done' else 'null'},doneDate:{'today()' if st=='done' else 'null'}{extra}}},true);"

    # 1. a course / book can't get steps: syncParent ignores it, the add form and the AI refuse it
    r = pg.evaluate("""async()=>{
      """+mk("hc1",",course:{chapters:[{id:'ch1',t:'',lessons:[{id:'l1',t:'درس',done:false,doneDate:null}]}]}",title="كورس")+"""
      """+mk("hc1s",",parentId:'hc1'",st="done",title="خطوة غلط")+"""
      await new Promise(r=>setTimeout(r,300));
      await syncParent('hc1');
      await new Promise(r=>setTimeout(r,300));
      const c=tasks.find(x=>x.id==='hc1').status;
      const f=document.createElement('form');f.dataset.addsub='hc1';f.innerHTML='<input value="جديدة">';document.body.appendChild(f);
      f.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));f.remove();
      await new Promise(r=>setTimeout(r,300));
      return {course:c,added:tasks.filter(x=>x.parentId==='hc1').length};
    }""")
    ok(r["course"]=="open","a course is not closed by a stray step "+str(r))
    ok(r["added"]==1,"no new step was added to the course "+str(r))

    # 2. editing a step of a reopened project doesn't close it again; closing the last step still closes it
    r = pg.evaluate("""async()=>{
      """+mk("hp",title="مشروع")+"""
      """+mk("hp1",",parentId:'hp'",st="done",title="خ1")+"""
      """+mk("hp2",",parentId:'hp'",st="done",title="خ2")+"""
      await new Promise(r=>setTimeout(r,300));
      openEditor(tasks.find(x=>x.id==='hp1'));await new Promise(r=>setTimeout(r,300));
      const n=document.querySelector('#f-notes');n.value='كلمة';n.dispatchEvent(new Event('input',{bubbles:true}));
      edSave(true);await new Promise(r=>setTimeout(r,900));
      return {parent:tasks.find(x=>x.id==='hp').status,notes:tasks.find(x=>x.id==='hp1').notes};
    }""")
    ok(r["notes"]=="كلمة","the edit is saved "+str(r))
    ok(r["parent"]=="open","editing a step keeps the reopened project open "+str(r))
    r = pg.evaluate("""async()=>{
      """+mk("hq",title="مشروع تاني")+"""
      """+mk("hq1",",parentId:'hq'",st="done",title="خ1")+"""
      """+mk("hq2",",parentId:'hq'",title="خ2")+"""
      await new Promise(r=>setTimeout(r,300));
      await toggleTask(tasks.find(x=>x.id==='hq2'));
      await new Promise(r=>setTimeout(r,500));
      return tasks.find(x=>x.id==='hq').status;
    }""")
    ok(r=="done","finishing the last step still closes the project "+str(r))

    # 3. restoring a step whose project is gone makes it a normal task
    r = pg.evaluate("""async()=>{
      const sub={title:'يتيم',area:'work',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,parentId:'gone-parent'};
      await trashCol.doc('tr-h3').set({kind:'task',id:'h3s',data:sub,subs:[],title:'يتيم',deletedAt:Date.now()});
      await new Promise(r=>setTimeout(r,300));
      await restoreTrash('tr-h3');await new Promise(r=>setTimeout(r,500));
      const t=tasks.find(x=>x.id==='h3s');return t?(t.parentId||''):'missing';
    }""")
    ok(r=="","a restored step with no project has no dead parentId "+str(r))

    # 4. reopening from the details clears the close note
    r = pg.evaluate("""async()=>{
      """+mk("hn",",closeNote:'لغاه العميل'",st="done",title="اتقفل بنوت",area="work")+"""
      await new Promise(r=>setTimeout(r,300));
      openEditor(tasks.find(x=>x.id==='hn'));await new Promise(r=>setTimeout(r,300));
      document.querySelector('#f-done').value='';
      edSave(true);await new Promise(r=>setTimeout(r,900));
      const t=tasks.find(x=>x.id==='hn');return {st:t.status,cn:t.closeNote||''};
    }""")
    ok(r["st"]=="open" and r["cn"]=="","reopening clears the close note "+str(r))

    # 5/6. the parent link: on the step's details and on the step row, opens the project page
    r = pg.evaluate("""async()=>{
      openEditor(tasks.find(x=>x.id==='hp2'));await new Promise(r=>setTimeout(r,400));
      const c=document.querySelector('#ed-crumb');
      const before={txt:c.textContent,id:c.dataset.crumb,role:c.getAttribute('role')};
      c.click();await new Promise(r=>setTimeout(r,600));
      return {before,view:view,proj:projId,overlay:document.querySelector('#overlay').hidden};
    }""")
    ok(r["before"]["id"]=="hp" and r["before"]["role"]=="link","the crumb in the details is a link to the project "+str(r))
    ok(r["view"]=="project" and r["proj"]=="hp","clicking it opens the project page "+str(r))
    ok(r["overlay"]==True,"the details closed when jumping to the project "+str(r))
    pg.screenshot(path="hierfix_page.png")
    r = pg.evaluate("""async()=>{
      await write('hp2',{planDate:today()});goView('today');await new Promise(r=>setTimeout(r,600));
      const tag=[...document.querySelectorAll('.tag.parent-of[data-crumb]')][0];
      if(!tag)return {tag:false};
      const id=tag.dataset.crumb;tag.click();await new Promise(r=>setTimeout(r,500));
      return {tag:true,view:view,proj:projId,id};
    }""")
    ok(r.get("tag") and r["view"]=="project" and r["proj"]==r["id"],"the «↳ project» tag on a row opens the project page "+str(r))
done()
