# 15 Dec (#95): after ticking every task, Today said «يومك فاضي. اكتب أول تاسك فوق ودوس Enter.», as if nothing had been
# planned, and asked for Enter on phones too. "Everything done" now gets its own message (announced, ✓ hidden from screen
# readers) with a link to «الجاي»; while routine items are still open it says only the tasks are done. «ودوس Enter» is hidden
# on touch screens. The spelling «خلصت» matches the header's «خلصت يومك كله».
rep('''(todayList.length?"":`<div class="empty big-empty">يومك فاضي. اكتب أول تاسك فوق ودوس Enter.</div>`)+''',
    '''(todayList.length?"":doneShown.length?`<div class="empty big-empty all-done" role="status">${rdn<routineItems.length?"خلصت كل التسكات النهارده":"خلصت كل حاجة النهارده"} <span aria-hidden="true">✓</span> <button type="button" class="h-link" data-nav="upcoming">بص على الجاي</button></div>`
      :`<div class="empty big-empty">يومك فاضي. اكتب أول تاسك فوق<span class="kbd-hint"> ودوس Enter</span>.</div>`)+''')
css(r'''@media (pointer:coarse){.kbd-hint{display:none}}
.big-empty.all-done{display:flex;gap:10px;align-items:center;justify-content:center;flex-wrap:wrap}''')
