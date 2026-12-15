# 15 Dec (#96): on desktop the side menu disappeared on Habits and Money. LISTV lists the pages that keep it; add both.
rep('''const LISTV=k=>["focus","notes","journal","files","week","proj","content"].includes(k);''',
    '''const LISTV=k=>["focus","notes","journal","files","week","proj","content","habits","money"].includes(k);''')
