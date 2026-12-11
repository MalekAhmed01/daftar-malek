# 1 Nov, review 2 (design/review-2/REPORT.md): remove what repeats or shows for nothing. Malek approved the whole list.
# - The rail and the lists showed the same places: the rail keeps only the logo and الإعدادات while the lists are on screen.
# - Search and the assistant had 3 and 2 buttons: the rail ones go (the header search and the floating star stay).
# - The header button that switches the details between a side panel and a pop-up lives in الإعدادات only.
css(r"""
html body.lists-on #rail .rl:not(.rl-home):not([data-nav="settings"]){display:none}
html body #rail [data-search],html body #rail [data-aiopen]{display:none!important}
html body #dock-tgl{display:none!important}
""")

# ---------- the task panel: «بيتكرر» only when the task repeats (or after «+ خليه يتكرر»), «قسّمه» and «امسح» as quiet links
before_section(r"""let edRepOpen=false,edRepLocked=false;
{const _o=openEditor;openEditor=function(t){edRepOpen=false;edRepLocked=!!(t&&(t.parentId||subsOf(t.id).length||t.status==="done"||t.repeatOf));_o(t)}}   // locked: steps, done tasks and copies never repeat
{const _p=paintEd;paintEd=function(){_p.apply(this,arguments);
  const f=document.getElementById("rep-field");if(!f)return;
  let a=document.getElementById("ed-rep-add");if(!a){a=document.createElement("button");a.type="button";a.id="ed-rep-add";a.className="ed-link";a.textContent="+ خليه يتكرر";f.after(a)}
  if(edRepLocked){a.hidden=true;return}
  if(edRep.length)edRepOpen=true;
  f.hidden=!edRepOpen;a.hidden=edRepOpen}}
document.addEventListener("click",e=>{if(!e.target.closest("#ed-rep-add"))return;edRepOpen=true;paintEd()});""")
css(r"""
html body #editor .ed-link{all:unset;cursor:pointer;color:var(--muted);font-size:13.5px;padding:8px 2px}
html body #editor .ed-link:hover{color:var(--accent)}
html body #editor .ed-link[hidden]{display:none}
html body #editor #ed-delete,html body #editor #ed-ai{background:none!important;border:0!important;box-shadow:none!important;min-height:0;padding:6px 10px;font-size:13.5px;color:var(--muted)}
html body #editor #ed-delete:hover{color:var(--red,#c0392b)}
""")

# ---------- the rest of review 2: quieter project step boxes, no repeated headings or empty bars, small slips
before_section(r"""function tidyPages(){
  document.querySelectorAll("h2").forEach(h=>{const t=h.textContent.trim();
    if(t==="البومودورو"&&view==="focus")h.hidden=true;                                    // the page is already called «تركيز»
    if(/^اللي خلص آخر 7 أيام/.test(t)&&/^0\s*تاسك/.test(t.replace(/^اللي خلص آخر 7 أيام\s*/,""))){      // nothing finished: one sentence, no five empty bars
      const s=h.closest("section");if(s)[...s.children].forEach(c=>{if(c!==h&&!c.classList.contains("empty"))c.hidden=true})}});
  document.querySelectorAll("a,button,.h-link").forEach(b=>{if(b.textContent.trim()==="إعدادات التايمر")b.hidden=true})}   // the timer settings live in الإعدادات
{const _r=render;render=function(){_r.apply(this,arguments);try{tidyPages()}catch(_){}}}""")
css(r"""
html body .pj-add:not(:focus-within):has(input:placeholder-shown) button{display:none}
html body .pj-add input:placeholder-shown{border-color:transparent;background:none;box-shadow:none;color:var(--muted)}
html body .pj-add input:placeholder-shown:focus{background:var(--paper);outline:2px solid var(--accent);outline-offset:-1px}
html body .goal-hint{background:none!important;font-size:13px;color:var(--muted)}
html body .rt-w{margin-inline-end:8px}
html body .dnav{margin-bottom:56px}
""")
css(r"""
html body .set-nav{padding-inline:6px}
""")
