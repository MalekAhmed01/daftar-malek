from harness import *
# 29 Nov 2026: three task fixes from the audit (v3parts/zzzzzzzzzzzzzzzzz_taskfix.py)
with page(1440,900) as pg:
    pg.set_default_timeout(5000)
    pg.wait_for_timeout(500)
    base="title:'x',area:'work',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',createdAt:Date.now(),doneAt:null,doneDate:null"

    # 1. picking «بكره» in the details and then editing must keep «بكره»
    r = pg.evaluate("""async()=>{
      await write('tf1',{title:'تاسك تجربة',area:'work',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null},true);
      await new Promise(r=>setTimeout(r,200));
      openEditor(tasks.find(x=>x.id==='tf1'));
      await new Promise(r=>setTimeout(r,300));
      const tm=plusDays(1);
      await setDay('tf1',tm);
      await new Promise(r=>setTimeout(r,300));
      const n=document.querySelector('#f-notes'); n.value='ملاحظة جديدة';
      n.dispatchEvent(new Event('input',{bubbles:true}));n.dispatchEvent(new Event('change',{bubbles:true}));
      try{await edSave()}catch(e){}
      try{edFlush()}catch(e){}
      await new Promise(r=>setTimeout(r,800));
      const t=tasks.find(x=>x.id==='tf1');
      return {tm,plan:t.planDate,notes:t.notes};
    }""")
    ok(r["plan"]==r["tm"],"editing details after choosing «بكره» keeps «بكره» "+str(r))
    ok(r["notes"]=="ملاحظة جديدة","the edit itself is saved")

    # 2. restoring a deleted sub-task reopens its closed parent
    r = pg.evaluate("""async()=>{
      await write('tf2p',{title:'أب',area:'work',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'done',planDate:'',createdAt:Date.now(),doneAt:Date.now(),doneDate:today()},true);
      await new Promise(r=>setTimeout(r,200));
      const sub={title:'فرعي',area:'work',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,parentId:'tf2p'};
      await trashCol.doc('tr-tf2').set({kind:'task',id:'tf2s',data:sub,subs:[],title:'فرعي',deletedAt:Date.now()});
      await new Promise(r=>setTimeout(r,300));
      await restoreTrash('tr-tf2');
      await new Promise(r=>setTimeout(r,500));
      return {parent:tasks.find(x=>x.id==='tf2p').status, sub:(tasks.find(x=>x.id==='tf2s')||{}).status};
    }""")
    ok(r["sub"]=="open" and r["parent"]=="open","restored open sub-task reopens its closed parent "+str(r))

    # 3. «+ النهارده» on a project whose old day passed adds it to today
    r = pg.evaluate("""async()=>{
      await write('tf3',{title:'مشروع قديم',area:'side',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:'2026-11-01',long:true,createdAt:Date.now(),doneAt:null,doneDate:null},true);
      await new Promise(r=>setTimeout(r,300));
      const b=document.createElement('button');b.dataset.plan='tf3';document.body.appendChild(b);b.click();b.remove();
      await new Promise(r=>setTimeout(r,500));
      return {plan:tasks.find(x=>x.id==='tf3').planDate,today:today()};
    }""")
    ok(r["plan"]==r["today"],"«+ النهارده» on a project with a past day sets today, not empty "+str(r))
    # and pressing it again still takes it off today
    r2 = pg.evaluate("""async()=>{const b=document.createElement('button');b.dataset.plan='tf3';document.body.appendChild(b);b.click();b.remove();
      await new Promise(r=>setTimeout(r,500));return tasks.find(x=>x.id==='tf3').planDate}""")
    ok(r2=="","pressing it again takes the project off today")
done()
