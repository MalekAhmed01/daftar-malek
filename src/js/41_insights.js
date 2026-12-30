// the wider look of the 30-day tab (#56): plain sentences from what is already in the notebook, nothing sent anywhere
function insightsList(){
  const days=anDays(30);   // today too, like the totals above it
  const per={};tasks.forEach(t=>{if(t.status==="done"&&t.doneDate&&!subsOf(t.id).length)per[t.doneDate]=(per[t.doneDate]||0)+1});
  const total=days.reduce((a,d)=>a+(per[d]||0),0),lines=[];
  if(total){const wd={};days.forEach(d=>{const k=new Date(d+"T12:00").toLocaleDateString("ar-u-nu-latn",{weekday:"long"});wd[k]=(wd[k]||0)+(per[d]||0)});
    const top=Object.entries(wd).sort((a,b)=>b[1]-a[1])[0];lines.push(`أنجزت <b>${total}</b> مهمة. أكثر يوم إنجازًا: <b>${esc(top[0])}</b> (${top[1]}).`);
    const idle=AREAS.filter(([k])=>!tasks.some(t=>t.area===k&&t.status==="done"&&days.includes(t.doneDate)));
    if(idle.length&&idle.length<AREAS.length)lines.push(`لم يُنجز شيء في: <b>${idle.map(a=>esc(a[1])).join("، ")}</b>.`)}
  // routine and finished tasks, joined by date, full days only (today is not over): only when both kinds of day happened enough to say anything
  if(routineItems.length){const good=[],other=[];anDays(31).slice(1).forEach(d=>{const done=(routineDays[d]||{}).done;if(!done)return;
      (routineItems.filter(i=>done[i.id]).length*2>=routineItems.length?good:other).push(per[d]||0)});
    const avg=a=>Math.round(a.reduce((x,y)=>x+y,0)/a.length*10)/10;
    if(good.length>=3&&other.length>=3)lines.push(`متوسط المهام في الأيام التي أنجزت فيها نصف عاداتك على الأقل: <b>${avg(good)}</b>، وفي الأيام الأخرى: <b>${avg(other)}</b>. <small>هذا ارتباط فقط، ولا يعني أن أحدهما سبب الآخر.</small>`)}
  return lines.length?`<ul>${lines.map(l=>`<li>${l}</li>`).join("")}</ul>`:anEmpty("تظهر الملاحظات بعد تسجيل أيام أكثر.")}
