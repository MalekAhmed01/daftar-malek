# 25 Oct: the done date can be changed («نسيت أعلّم عليه امبارح»).
# Rare, so it stays a folded line «خلص يوم: …» (like الملاحظات) on a task that is already done; one tap opens the date.
# Save already moves doneDate/doneAt.
rep('''      <input id="f-done" type="date">
    </div>''', '''    </div>
    <details class="field" id="done-field" hidden><summary class="lab" style="cursor:pointer">خلص يوم: <span id="done-sum"></span></summary><input id="f-done" type="date" aria-label="خلص يوم"></details>''')
rep('''  $("#f-done").value=t?.status==="done"?(t.doneDate||""):"";''',
    '''  $("#f-done").value=t?.status==="done"?(t.doneDate||""):"";$("#f-done").max=today();$("#done-field").hidden=!(t&&t.status==="done");$("#done-field").open=false;paintDoneSum();''')
before_section(r"""function paintDoneSum(){const v=$("#f-done").value,s=$("#done-sum");if(s)s.textContent=!v?"—":v===today()?"النهارده":fmtDay(v)}
document.addEventListener("input",e=>{if(e.target.id==="f-done")paintDoneSum()});""")
