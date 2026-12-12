# 31 Oct: Haidi's friend (voice note of 23 Oct, point 3): «لما تفتح قسم بتنزل لستة طويلة جدًا، محتاجة تتقسم».
# Nothing is removed («المعادلة الصعبة»): a section of the task pages (كل التسكات، وكل قسم) shows its first 6 tasks (the list is
# already sorted red, blue, black), and the rest is one tap away: «عرض N كمان». A list that is only one over the limit stays whole.
# The open state is not saved: it closes when you go to another page.

rep('''<section class="section"><h2>${title}<small>${list.length}</small></h2>${list.length?list.map(t=>row(t,opts)).join("")''',
    '''<section class="section"><h2>${title}<small>${list.length}</small></h2>${list.length?listRows("s:"+title,list,opts)''')
rep('''${shut?"":list.length?list.map(t=>row(t,opts)).join("")''',
    '''${shut?"":list.length?listRows(key,list,opts)''')

before_section(r"""const LONG_AT=6;let moreOpen=new Set();
function listRows(key,list,opts){
  const rows=l=>l.map(t=>row(t,opts)).join("");
  if(!(opts&&opts.noArea)||list.length<=LONG_AT+1)return rows(list);
  if(moreOpen.has(key))return rows(list)+`<button type="button" class="h-link more-l" data-more="${esc(key)}" aria-expanded="true">أقل</button>`;
  return rows(list.slice(0,LONG_AT))+`<button type="button" class="h-link more-l" data-more="${esc(key)}" aria-expanded="false">عرض ${list.length-LONG_AT} كمان</button>`}
document.addEventListener("click",e=>{const b=e.target.closest("[data-more]");if(!b)return;const k=b.dataset.more;
  moreOpen.has(k)?moreOpen.delete(k):moreOpen.add(k);render();
  const nb=[...document.querySelectorAll("[data-more]")].find(x=>x.dataset.more===k);if(nb)nb.focus()});
{const _g=goView;goView=function(){moreOpen.clear();return _g.apply(this,arguments)}}""")

css(r"""html body .more-l{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;justify-content:center;width:100%;min-height:40px;margin-top:4px;border-radius:8px;font-size:13.5px;font-weight:600;color:var(--accent)}
html body .more-l:hover{background:var(--accent-soft)}
html body .more-l:focus-visible{box-shadow:0 0 0 2px var(--accent)}""")
