# 29 Nov 2026: three small task fixes found by the audit (confirmed by running them), no data shape changes.
#  1. Saving task details uses the LIVE task, not the copy opened earlier. Before, picking «بكره» from the day menu and then
#     editing the notes wiped the day (the old copy still said «النهارده»).
#  2. Restoring a sub-task from the trash re-syncs its parent (a parent closed when the last sub-task was deleted reopens).
#  3. «+ النهارده» on a project / course / book whose old day passed adds it to today instead of clearing the day.

# ---------- 1. edSave works from the live task ----------
rep('''  const wantToday=$("#f-today").checked;
  const data={title,area,pri:edPri,client:par?''',
    '''  const wantToday=$("#f-today").checked;
  if(editing){const _live=tasks.find(x=>x.id===editing.id);if(_live)editing=_live}
  const data={title,area,pri:edPri,client:par?''')

# ---------- 2. restoring a sub-task re-syncs its parent ----------
rep('''else{await col.doc(x.oid).set(x.data);for(const s of x.subs||[])await col.doc(s.id).set(s.data)}
    await trashCol.doc(xid).delete();toast("رجع ✓")}''',
    '''else{await col.doc(x.oid).set(x.data);for(const s of x.subs||[])await col.doc(s.id).set(s.data);
      if(x.data&&x.data.parentId){await new Promise(r=>setTimeout(r,0));await syncParent(x.data.parentId)}}
    await trashCol.doc(xid).delete();toast("رجع ✓")}''')

# ---------- 3. «+ النهارده» on a long item with a past day ----------
rep('''const on=t.planDate&&t.planDate<=today()||t.planDate>today();
    if(on&&t.noteId''',
    '''const on=(t.planDate&&(isLong(t)?t.planDate===today():t.planDate<=today()))||t.planDate>today();
    if(on&&t.noteId''')
