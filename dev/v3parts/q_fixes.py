# 25 Oct: four of Malek's notebook subtasks.

# 1. Meetings vanished from «النهارده»: the browser time box starts on AM, so «1:39» was saved as 01:39, already past, and hidden.
#    A time from 1 to 11 that has already passed today but is still ahead at +12 hours is the afternoon one (same as the quick box parser).
before_section(r"""function pmFix(date,time){if(!date||!time)return time;const [h,mi]=time.split(":").map(Number);
  if(h>=1&&h<12){const at=meetAt({date,time}),now=Date.now();if(at<now&&at+12*3600e3>now)return String(h+12).padStart(2,"0")+":"+String(mi).padStart(2,"0")}
  return time}""")
rep('''    mt={title:mt.title,date:dv||mt.date,time:tv}}''', '''    mt={title:mt.title,date:dv||mt.date,time:pmFix(dv||mt.date,tv)}}''')
rep('''time:$("#me-time").value};if(!d.date||!d.time)return;''', '''time:$("#me-time").value};if(!d.date||!d.time)return;d.time=pmFix(d.date,d.time);''')

# 2. A subtask done today shows in «خلص النهارده» (with «↳ its parent»), unless its parent is in the list too (then it is inside it).
rep('''  const doneShown=doneToday.filter(isTop);''', '''  const doneShown=doneToday.filter(t=>isTop(t)||!doneToday.some(p=>p.id===t.parentId));''')

# 3. Courses: chapters are optional. Lessons added with no chapter name go into one unnamed group («الدروس»).
rep('''<span>${esc(ch.t)}</span></button><span class="c-n">''', '''<span>${esc(ch.t||"الدروس")}</span></button><span class="c-n">''')
rep('''`<p class="c-empty">ضيف أول فصل ودروسه تحت.</p>`''', '''`<p class="c-empty">ضيف الدروس تحت. الفصول اختيارية.</p>`''')
rep('''<input id="chname2-${t.id}" placeholder="اسم الفصل، مثلاً: الفصل ${chs.length+1}" maxlength="80" aria-label="اسم الفصل">''', '''<input id="chname2-${t.id}" placeholder="اسم الفصل (اختياري)" maxlength="80" aria-label="اسم الفصل، اختياري">''')
rep('''placeholder="الدروس: كل درس في سطر، أو اكتب عددهم بس (مثلاً 5)" aria-label="الدروس"></textarea>
      <button class="btn" type="submit">+ فصل</button>''', '''placeholder="الدروس أو الفيديوهات: كل واحد في سطر، أو عددهم بس (مثلاً 5)" aria-label="الدروس"></textarea>
      <button class="btn" type="submit">+ دروس</button>''')
rep('''    const name=$("#chname2-"+id).value.trim()||("الفصل "+(((t.course||{}).chapters||[]).length+1));const raw=$("#chles-"+id).value.trim();
    let names=[];if(/^\\d+$/.test(raw)){const k=Math.min(200,+raw);names=[...Array(k)].map((_,i)=>"درس "+(i+1))}''',
'''    const name=$("#chname2-"+id).value.trim();const raw=$("#chles-"+id).value.trim();
    const loose=!name&&(((t.course||{}).chapters)||[]).find(x=>!x.t),from=loose?loose.lessons.length:0;
    let names=[];if(/^\\d+$/.test(raw)){const k=Math.min(200,+raw);names=[...Array(k)].map((_,i)=>"درس "+(from+i+1))}''')
rep('''    await setCourse(id,c=>{c.chapters.push({id:"ch"+base,t:name,lessons:names.map((x,i)=>({id:"l"+base+"_"+i,t:x,done:false,doneDate:null}))})});
    toast(`اتضاف «${name}»: ${names.length} درس`)}});''',
'''    const les=names.map((x,i)=>({id:"l"+base+"_"+i,t:x,done:false,doneDate:null}));
    await setCourse(id,c=>{const g=!name&&c.chapters.find(x=>!x.t);if(g)g.lessons.push(...les);else c.chapters.push({id:"ch"+base,t:name,lessons:les})});
    toast(name?`اتضاف «${name}»: ${names.length} درس`:`اتضاف ${names.length} درس`)}});''')

# 4. Hours goals: Malek writes the goal's name himself, then links it to what it counts (section, kind, client, project or course).
rep('''function goalName(on){const [ty,a,b]=on.split(":");''', '''const goalLabel=g=>(g.name||"").trim()||goalName(g.on);
function goalName(on){const [ty,a,b]=on.split(":");''')
rep('''  const rows=goals.map(g=>({g,s:goalStats(g),n:goalName(g.on)}));''', '''  const rows=goals.map(g=>({g,s:goalStats(g),n:goalLabel(g)}));''')
rep('''    ${goals.map((g,i)=>`<div class="srow goal-ed"><select data-goalon="${i}" aria-label="الهدف على إيه">${goalOptions(g.on)}</select>''',
'''    ${goals.map((g,i)=>`<div class="srow goal-ed"><input type="text" class="g-name" data-goalname="${i}" value="${esc(g.name||"")}" maxlength="40" placeholder="${esc(goalName(g.on))}" aria-label="اسم الهدف"><span class="g-on">بيتحسب من</span><select data-goalon="${i}" aria-label="بيتحسب من إيه">${goalOptions(g.on)}</select>''')
rep('''<div class="note">الوقت بيتحسب من جلسات التركيز، والأسبوع بيبدأ السبت. هدف المشروع بيحسب وقت خطواته كمان.</div>''',
    '''<div class="note">اكتب اسم الهدف زي ما تحب، واختار هو بيتحسب من أنهي قسم أو نوع أو عميل أو مشروع أو كورس. الوقت بيتحسب من جلسات التركيز، والأسبوع بيبدأ السبت.</div>''')
rep('''    goals.push({id:"g"+sid(),on:pick,h:3});render();await saveGoals();const l=[...document.querySelectorAll("[data-goalon]")].pop();if(l)l.focus();return}''',
    '''    goals.push({id:"g"+sid(),name:"",on:pick,h:3});render();await saveGoals();const l=[...document.querySelectorAll("[data-goalname]")].pop();if(l)l.focus();return}''')
rep('''  if(t.dataset.goalon!==undefined){goals[+t.dataset.goalon].on=t.value;await saveGoals();render()}''',
    '''  if(t.dataset.goalon!==undefined){goals[+t.dataset.goalon].on=t.value;await saveGoals();render()}
  if(t.dataset.goalname!==undefined){goals[+t.dataset.goalname].name=t.value.trim().slice(0,40);await saveGoals();render()}''')
css(r"""body .goal-ed{flex-wrap:wrap;gap:8px}
body .goal-ed .g-name{flex:1 1 160px;min-width:0}
body .goal-ed .g-on{color:var(--muted);font-size:13px}
body .goal-ed select{flex:1 1 160px;min-width:0}""")
