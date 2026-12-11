# Settings: sections redesigned. One clean card per section: grip to drag, name, open-task count, ↑ ↓, delete (icon);
# kinds as chips you can rename in place, hide/show, add. Reordering now saves (it didn't before), routine ↑ too.
import re as _re
_m=_re.search(r'  const areasHtml=d\.list\.map\(.*?data-saadd="1">\+ قسم جديد</button></div>`;\n', src, _re.S)
assert _m, "areasHtml not found"
src=src[:_m.start()]+r'''  const TRASH=`<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>`;
  const areasHtml=`<div class="ar-list">`+d.list.map(([k,name],i)=>{const all=tasks.filter(t=>t.area===k).length,open=tasks.filter(t=>t.area===k&&t.status!=="done"&&!t.parentId).length;
    const ask=d.ask===i?`<div class="del-ask"><span>فيه ${all} تاسك في «${esc(name)}». انقلهم لـ</span><select id="sa-move" aria-label="انقلهم لقسم">${d.list.filter((_,j)=>j!==i).map(([kk,nn])=>`<option value="${kk}">${esc(nn)}</option>`).join("")}</select><span class="da-b"><button class="mini danger" type="button" data-sadelok="${i}">انقل وامسح</button><button class="mini" type="button" data-sadelno="1">إلغاء</button></span></div>`:"";
    const kinds=k==="work"?`<span class="ar-note">${FIXED.work}</span>`:`${(d.kinds[k]||[]).map(([kk,nn],j)=>{const off=d.hidden.includes(k+":"+kk);
        return `<span class="kc ${off?"off":""}"><input type="text" data-skind="${k}|${j}" value="${esc(nn)}" size="${Math.max(3,[...nn].length)}" aria-label="اسم النوع" maxlength="24"><button type="button" class="kx" data-shide="${k}:${kk}" title="${off?"رجّع النوع":"خبّي النوع"}" aria-label="${off?"رجّع النوع":"خبّي النوع"}">${off?"↺":"×"}</button></span>`}).join("")}
        <button type="button" class="kc add" data-skadd="${k}">+ نوع</button>${FIXED[k]?`<span class="ar-note">${FIXED[k]}</span>`:""}`;
    return `<div class="ar" data-ari="${i}"><div class="ar-h">
        <span class="ar-grip" draggable="true" data-ardrag="${i}" title="اسحب عشان ترتّب" aria-hidden="true"><svg width="10" height="16" viewBox="0 0 10 16"><g fill="currentColor"><circle cx="2" cy="3" r="1.4"/><circle cx="8" cy="3" r="1.4"/><circle cx="2" cy="8" r="1.4"/><circle cx="8" cy="8" r="1.4"/><circle cx="2" cy="13" r="1.4"/><circle cx="8" cy="13" r="1.4"/></g></svg></span>
        <input type="text" class="ar-name" data-sname="${i}" value="${esc(name)}" aria-label="اسم القسم" maxlength="30">
        <span class="ar-n">${open?`${open} مفتوح`:"فاضي"}</span>
        <span class="ar-btns"><button type="button" class="x" data-saup="${i}" aria-label="حرّك «${esc(name)}» لفوق" ${i?"":"disabled"}>↑</button><button type="button" class="x" data-sadown="${i}" aria-label="حرّك «${esc(name)}» لتحت" ${i<d.list.length-1?"":"disabled"}>↓</button>
        ${FIXED[k]?`<span class="x ghost" title="القسم ده أساسي ومينفعش يتمسح"></span>`:`<button type="button" class="x del" data-sadel="${i}" aria-label="امسح قسم «${esc(name)}»" title="امسح القسم">${TRASH}</button>`}</span></div>
      ${ask}<div class="ar-kinds">${kinds}</div></div>`}).join("")+`</div><div class="srow"><button type="button" class="mini" data-saadd="1">+ قسم جديد</button></div>`;
'''+src[_m.end():]

# saves that were missing
rep('''if(i>0){[d.list[i-1],d.list[i]]=[d.list[i],d.list[i-1]];d.ask=-1;render()}return}''', '''if(i>0){[d.list[i-1],d.list[i]]=[d.list[i],d.list[i-1]];d.ask=-1;render();queueSave();const f=document.querySelector(`[data-saup="${i-1}"]`);if(f&&!f.disabled)f.focus()}return}
  if(b.dataset.sadown){const i=+b.dataset.sadown;if(i<d.list.length-1){[d.list[i+1],d.list[i]]=[d.list[i],d.list[i+1]];d.ask=-1;render();queueSave();const f=document.querySelector(`[data-sadown="${i+1}"]`);if(f&&!f.disabled)f.focus()}return}''')
rep('''if(i>0){[d.routine[i-1],d.routine[i]]=[d.routine[i],d.routine[i-1]];render()}return}''', '''if(i>0){[d.routine[i-1],d.routine[i]]=[d.routine[i],d.routine[i-1]];render();queueSave()}return}''')

before_section(r"""let arFrom=-1;
document.addEventListener("dragstart",e=>{const g=e.target.closest&&e.target.closest("[data-ardrag]");if(!g)return;arFrom=+g.dataset.ardrag;
  e.dataTransfer.effectAllowed="move";try{e.dataTransfer.setData("text/plain",String(arFrom))}catch(_){}
  const row=g.closest(".ar");if(row){row.classList.add("dragging");try{e.dataTransfer.setDragImage(row,20,20)}catch(_){}}});
document.addEventListener("dragover",e=>{if(arFrom<0)return;const r=e.target.closest&&e.target.closest(".ar");if(!r)return;e.preventDefault();
  document.querySelectorAll(".ar.over").forEach(x=>x!==r&&x.classList.remove("over"));r.classList.add("over")});
document.addEventListener("dragend",()=>{arFrom=-1;document.querySelectorAll(".ar.over,.ar.dragging").forEach(x=>x.classList.remove("over","dragging"))});
document.addEventListener("drop",e=>{if(arFrom<0||!setDraft)return;const r=e.target.closest&&e.target.closest(".ar");if(!r)return;e.preventDefault();
  const to=+r.dataset.ari,from=arFrom;arFrom=-1;if(to===from){render();return}
  const it=setDraft.list.splice(from,1)[0];setDraft.list.splice(to,0,it);setDraft.ask=-1;render();queueSave()});
document.addEventListener("input",e=>{const t=e.target;if(t.dataset&&t.dataset.skind)t.size=Math.max(3,[...t.value].length)});
""")

css(""".ar-list{display:flex;flex-direction:column;gap:8px}
.ar{border:1px solid var(--line);border-radius:12px;background:var(--sheet);padding:8px 10px 10px;transition:border-color .15s,box-shadow .15s,opacity .15s}
.ar.over{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent-soft)}.ar.dragging{opacity:.5}
.ar-h{display:flex;align-items:center;gap:6px}
.ar-grip{cursor:grab;color:var(--muted);padding:6px 4px;display:grid;place-items:center;border-radius:6px;opacity:.7}.ar-grip:hover{opacity:1;background:var(--paper)}
.ar-grip:active{cursor:grabbing}
.sets .ar input.ar-name{flex:1 1 auto;font-weight:600;font-size:15px;background:transparent;border-color:transparent;padding:6px 8px}
.sets .ar input.ar-name:hover{border-color:var(--line)}.sets .ar input.ar-name:focus{background:var(--paper);border-color:var(--accent);outline:none}
.ar-n{font-size:12.5px;color:var(--muted);white-space:nowrap}
.ar-btns{display:flex;align-items:center;gap:2px}.ar-btns .x[disabled]{background:var(--grid);color:var(--muted);cursor:not-allowed}
.sets .x.del:hover{color:var(--red,#B3261E);background:color-mix(in srgb,var(--red,#B3261E) 10%,transparent)}.x.ghost{visibility:hidden}
.ar-kinds{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:6px 0 0;padding-inline-start:26px}
.kc{display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:99px;background:var(--paper);padding:0 4px 0 2px;font-size:13px}
.kc:focus-within{border-color:var(--accent)}
.sets .ar .kc input[type=text]{all:unset;field-sizing:content;width:auto;max-width:14em;font:inherit;font-size:13px;color:var(--ink);padding:5px 8px;min-width:2.5em;flex:none}
.kc .kx{all:unset;cursor:pointer;width:22px;height:22px;display:grid;place-items:center;border-radius:50%;color:var(--muted);font-size:14px}
.kc .kx:hover{background:var(--line);color:var(--ink)}.kc .kx:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.kc.off{border-style:dashed}.sets .kc.off input[type=text]{color:var(--muted);text-decoration:line-through}
button.kc.add{all:unset;cursor:pointer;border:1px dashed var(--line);border-radius:99px;padding:5px 12px;font-size:13px;color:var(--accent)}
button.kc.add:hover{border-color:var(--accent)}button.kc.add:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.ar-note{flex-basis:100%;font-size:12.5px;color:var(--muted)}
.ar .del-ask{margin:8px 0 0;display:flex;flex-wrap:wrap;gap:8px;align-items:center;background:var(--paper);border-radius:8px;padding:10px;font-size:13.5px}
.da-b{display:flex;gap:6px}
.sets select,.sets input[type=number]{font:inherit;font-size:14px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:7px 10px}
.sets select{padding-inline-end:28px}
@media (max-width:520px){.ar-n{display:none}.ar-kinds{padding-inline-start:0}}""")
