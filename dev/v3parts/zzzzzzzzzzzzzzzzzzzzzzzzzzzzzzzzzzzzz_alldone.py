# 15 Dec (#95): after ticking every task, Today said «يومك فاضي. اكتب أول تاسك فوق ودوس Enter.», as if nothing had been
# planned, and asked for Enter on phones too. "Everything done" now gets its own message and a link to tomorrow; «ودوس Enter»
# is hidden on touch screens.
rep('''(todayList.length?"":`<div class="empty big-empty">يومك فاضي. اكتب أول تاسك فوق ودوس Enter.</div>`)+''',
    '''(todayList.length?"":doneShown.length?`<div class="empty big-empty all-done">خلّصت كل حاجة النهارده ✓ <button type="button" class="mini" data-nav="upcoming">بص على بكره</button></div>`
      :`<div class="empty big-empty">يومك فاضي. اكتب أول تاسك فوق<span class="kbd-hint"> ودوس Enter</span>.</div>`)+''')
css(r'''@media (pointer:coarse){.kbd-hint{display:none}}
.big-empty.all-done{display:flex;gap:10px;align-items:center;justify-content:center;flex-wrap:wrap}''')
