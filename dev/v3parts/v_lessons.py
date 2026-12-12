# 25 Oct: a lesson got 3 copies of its «today» task.
# How: ticking lesson 04 ticked its task; unticking the lesson left the task done; then «+ النهارده» found that done task,
# made a new one, and every press after that found the same done task again and made another.
# Now: a lesson has one task. Unticking the lesson reopens it, and «+ النهارده» reopens it instead of making a copy.
rep('''const lessonTask=(tid,cid,lid)=>tasks.find(x=>x.lessonOf===tid&&x.lesson===cid+"|"+lid)||null;''',
    '''const lessonTask=(tid,cid,lid)=>{const all=tasks.filter(x=>x.lessonOf===tid&&x.lesson===cid+"|"+lid);return all.find(x=>x.status!=="done")||all[0]||null};''')
rep('''  if(lt&&lt.status!=="done"){const on=lt.planDate&&lt.planDate<=today();await write(lt.id,{planDate:on?"":today()});render();toast(on?"اتشال من النهارده":"اتحط في النهارده");return}''',
    '''  if(lt&&lt.status!=="done"){const on=lt.planDate&&lt.planDate<=today();await write(lt.id,{planDate:on?"":today()});render();toast(on?"اتشال من النهارده":"اتحط في النهارده");return}
  if(lt){await applyDone(lt,false,{closeNote:""});await write(lt.id,{planDate:today()});render();toast("اتحط في النهارده");return}''')
rep('''     if(lt&&x&&x.done&&lt.status!=="done"){await applyDone(lt,true);render()}}return}''',
    '''     if(lt&&x&&x.done&&lt.status!=="done"){await applyDone(lt,true);render()}
     else if(lt&&x&&!x.done&&lt.status==="done"){await applyDone(lt,false,{closeNote:""});render()}}return}''')
