# Courses, done properly:
# - every lesson has a name; add a chapter with all its lessons at once (one per line, or just a number)
# - the row shows the next lesson; the next lesson is highlighted inside
# - «تعديل» on a chapter: rename the chapter and its lessons, add one, delete one, delete the chapter
rep(''':"ضيف الفصول"}</button>`)}''', ''':"ضيف الفصول"}</button>`);
    {const nx=courseNext(t.course);if(nx&&t.status!=="done")meta.push(`<span class="tag next-les">الجاي: ${esc(clip(nx.l.t,34))}</span>`)}}''')
rep('''${t.course&&expanded.has("c:"+t.id)?courseBlock(t):""}''', '''${t.course&&expanded.has("c:"+t.id)?courseBlock2(t):""}''')

before_section(r"""function courseNext(c){for(const ch of (c&&c.chapters)||[])for(const l of ch.lessons||[])if(!l.done)return {ch,l};return null}
let chEdit="";
function courseBlock2(t){const chs=t.course.chapters||[];const [d,n]=courseCount(t.course);const nx=courseNext(t.course);
  const pct=n?Math.round(d/n*100):0;
  const head=n?`<div class="c-head"><div class="c-bar"><i style="transform:scaleX(${pct/100})"></i></div><span><b>${pct}%</b> · ${d} من ${n} درس${nx?"":" · خلصت كل الدروس"}</span></div>`:`<p class="c-empty">ضيف أول فصل ودروسه تحت.</p>`;
  return `<div class="course2">${head}
    ${n&&d===n&&t.status!=="done"?`<div class="next"><b>كل الدروس خلصت.</b> <button class="mini" type="button" data-toggle="${t.id}">علّم الكورس خلص</button></div>`:""}
    ${chs.map(ch=>{const ld=ch.lessons.filter(l=>l.done).length,all=ch.lessons.length,open=!folded.has("ch:"+ch.id),ed=chEdit===ch.id;
      return `<div class="c-ch ${ld===all&&all?"full":""}">
        <div class="c-ch-h"><button type="button" class="fold" data-fold="ch:${ch.id}" aria-expanded="${open}">${ARR}<span>${esc(ch.t)}</span></button><span class="c-n">${ld}/${all}</span>
          <button type="button" class="mini" data-chedit="${t.id}|${ch.id}">${ed?"تمام":"تعديل"}</button></div>
        ${open||ed?`<div class="c-les">${ed?`<div class="c-l ed"><input class="c-in" data-chname="${t.id}|${ch.id}" value="${esc(ch.t)}" aria-label="اسم الفصل"></div>`:""}
          ${ch.lessons.map(l=>ed?`<div class="c-l ed"><input class="c-in" data-lesname="${t.id}|${ch.id}|${l.id}" value="${esc(l.t)}" aria-label="اسم الدرس"><button type="button" class="x" data-lesdel="${t.id}|${ch.id}|${l.id}" aria-label="امسح الدرس">×</button></div>`
            :`<button type="button" class="c-l ${l.done?"on":""} ${nx&&nx.l.id===l.id?"nx":""}" data-les="${t.id}|${ch.id}|${l.id}" aria-pressed="${!!l.done}"><span class="c-box"></span><span class="c-t">${esc(l.t)}</span>${l.done&&l.doneDate?`<small>${esc(fmtShort(l.doneDate))}</small>`:""}</button>`).join("")}
          ${ed?`<div class="c-tools"><form class="inline" data-lesadd2="${t.id}|${ch.id}"><input placeholder="درس جديد" maxlength="80" aria-label="درس جديد"><button class="btn" type="submit">+ درس</button></form><button class="mini danger" type="button" data-chdel="${t.id}|${ch.id}">امسح الفصل</button></div>`:""}</div>`:""}
      </div>`}).join("")}
    <form class="c-add" data-chadd2="${t.id}"><input id="chname2-${t.id}" placeholder="اسم الفصل، مثلاً: الفصل ${chs.length+1}" maxlength="80" aria-label="اسم الفصل">
      <textarea id="chles-${t.id}" rows="2" placeholder="الدروس: كل درس في سطر، أو اكتب عددهم بس (مثلاً 5)" aria-label="الدروس"></textarea>
      <button class="btn" type="submit">+ فصل</button></form></div>`}
document.addEventListener("click",async e=>{
  const ce=e.target.closest("[data-chedit]");if(ce){const cid=ce.dataset.chedit.split("|")[1];chEdit=chEdit===cid?"":cid;render();
    const f=document.querySelector(`[data-chname$="|${cid}"]`);if(f)f.focus();return}
  const ld=e.target.closest("[data-lesdel]");if(ld){const [tid,cid,lid]=ld.dataset.lesdel.split("|");
    await setCourse(tid,c=>{const h=c.chapters.find(x=>x.id===cid);h.lessons=h.lessons.filter(x=>x.id!==lid)});return}
});
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset)return;
  if(el.dataset.chname){const [tid,cid]=el.dataset.chname.split("|");const v=el.value.trim();if(v)await setCourse(tid,c=>{c.chapters.find(x=>x.id===cid).t=v})}
  if(el.dataset.lesname){const [tid,cid,lid]=el.dataset.lesname.split("|");const v=el.value.trim();if(v)await setCourse(tid,c=>{c.chapters.find(x=>x.id===cid).lessons.find(x=>x.id===lid).t=v})}});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset)return;
  if(f.dataset.lesadd2){e.preventDefault();const [tid,cid]=f.dataset.lesadd2.split("|");const v=f.querySelector("input").value.trim();if(!v)return;
    await setCourse(tid,c=>{c.chapters.find(x=>x.id===cid).lessons.push({id:"l"+sid(),t:v,done:false,doneDate:null})});
    const n=document.querySelector(`[data-lesadd2="${tid}|${cid}"] input`);if(n)n.focus();return}
  if(f.dataset.chadd2){e.preventDefault();const id=f.dataset.chadd2;const t=tasks.find(x=>x.id===id);if(!t)return;
    const name=$("#chname2-"+id).value.trim()||("الفصل "+(((t.course||{}).chapters||[]).length+1));const raw=$("#chles-"+id).value.trim();
    let names=[];if(/^\d+$/.test(raw)){const k=Math.min(200,+raw);names=[...Array(k)].map((_,i)=>"درس "+(i+1))}
    else names=raw.split(/\n|،|,/).map(x=>x.trim()).filter(Boolean).slice(0,200);
    if(!names.length){toast("اكتب الدروس أو عددهم");$("#chles-"+id).focus();return}
    const base=sid();
    await setCourse(id,c=>{c.chapters.push({id:"ch"+base,t:name,lessons:names.map((x,i)=>({id:"l"+base+"_"+i,t:x,done:false,doneDate:null}))})});
    toast(`اتضاف «${name}»: ${names.length} درس`)}});
""")

css(""".course2{grid-column:1/-1;margin-inline-start:32px;padding:8px 0 4px;padding-inline-start:12px;border-inline-start:2px solid var(--line);display:flex;flex-direction:column;gap:8px}
.c-head{display:flex;flex-direction:column;gap:6px;font-size:13.5px;color:var(--muted)}.c-head b{color:var(--ink)}
.c-empty{margin:0;font-size:13.5px;color:var(--muted)}
.c-bar{height:8px;border-radius:99px;background:var(--line);overflow:hidden}.c-bar i{display:block;width:100%;height:100%;background:var(--done);border-radius:99px;transform-origin:right center;transition:transform .4s}
.c-ch{border:1px solid var(--line);border-radius:10px;background:var(--sheet);overflow:hidden}
.c-ch.full{border-color:color-mix(in srgb,var(--done) 45%,var(--line))}
.c-ch-h{display:flex;align-items:center;gap:8px;padding:6px 10px}.c-ch-h .fold{flex:1;font-weight:600;font-size:14.5px;text-align:start}.c-n{font-size:12.5px;color:var(--muted);font-variant-numeric:tabular-nums}
.c-les{display:flex;flex-direction:column;border-top:1px solid var(--line)}
.c-l{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;gap:10px;padding:9px 12px;font-size:14px;border-bottom:1px solid var(--line);min-height:40px}
.c-l:last-child{border-bottom:0}.c-l:hover{background:var(--paper)}.c-l:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}
.c-l small{margin-inline-start:auto;color:var(--muted);font-size:12px}
.c-box{width:18px;height:18px;border-radius:50%;border:2px solid var(--muted);flex:0 0 18px;box-sizing:border-box;display:grid;place-items:center;transition:background .15s,border-color .15s}
.c-l.on .c-box{background:var(--done);border-color:var(--done)}.c-l.on .c-box::after{content:"";width:4px;height:8px;border:solid var(--sheet);border-width:0 2px 2px 0;transform:translateY(-1px) rotate(45deg)}
.c-l.on .c-t{color:var(--muted);text-decoration:line-through}
.c-l.nx{background:var(--accent-soft)}.c-l.nx .c-box{border-color:var(--accent)}
.c-l.ed{cursor:default;padding:6px 10px}.c-l.ed:hover{background:none}
.c-in{flex:1;min-width:0;font:inherit;font-size:14px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:6px 9px}
.c-tools{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 10px}.c-tools .inline{flex:1;min-width:200px}
.c-add{display:flex;flex-direction:column;gap:6px}.c-add input,.c-add textarea{font:inherit;font-size:14px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:9px;padding:8px 10px;resize:vertical}
.c-add .btn{align-self:flex-start}
.tag.next-les{color:var(--accent)}""")
