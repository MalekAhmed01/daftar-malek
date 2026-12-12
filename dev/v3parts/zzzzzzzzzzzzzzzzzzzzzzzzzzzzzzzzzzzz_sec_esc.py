# 12 Dec 2026 (review 1.1): three fields the code treats as enums or dates went into HTML attributes as they were:
# task pri (class="task p-…"), note colour (data-c="…") and meeting date/time (value="…" in the edit form).
# A data file or an imported file holding  x"><img onerror=…>  in one of them ran script on the page, which holds the GitHub key.
# Two layers: 1) every one of these attributes now goes through esc();
#             2) the value is checked once when the data arrives: pri in red/blue/black (anything else = the default blue),
#                colour in the notes palette (anything else = no colour), date YYYY-MM-DD and time HH:MM (anything else = empty,
#                so the meeting is simply not listed as upcoming).
# Review round (12 Dec): a book's total and page went raw into value= and text; they are read as whole numbers when tasks load.
rep('''  return `<div class="task p-${t.pri||"black"} ''', '''  return `<div class="task p-${esc(t.pri||"black")} ''')
rep('''  return `<div class="sub p-${s.pri||"black"} ''', '''  return `<div class="sub p-${esc(s.pri||"black")} ''')
rep('''data-c="${n.color||""}"''', '''data-c="${esc(n.color||"")}"''', 2)
rep('''id="kc" data-c="${kc.color}"''', '''id="kc" data-c="${esc(kc.color)}"''')
rep('''<input id="me-date" type="date" value="${m.date}"''', '''<input id="me-date" type="date" value="${esc(m.date)}"''')
rep('''<input id="me-time" type="time" value="${m.time}"''', '''<input id="me-time" type="time" value="${esc(m.time)}"''')
rep('''if(x.pri==="yellow")x.pri="blue";return x});const first=!loaded;''',
    '''if(x.pri==="yellow")x.pri="blue";if(x.pri&&!PRI.some(p=>p[0]===x.pri))x.pri="blue";if(x.book&&typeof x.book==="object")x.book={...x.book,total:Math.max(0,parseInt(x.book.total,10)||0),page:Math.max(0,parseInt(x.book.page,10)||0)};return x});const first=!loaded;''')
rep('''notes=snap.docs.map(d=>{const x={id:d.id,...d.data()};const m=LEGACY[x.area];if(m)x.area=m[0];return x});''',
    '''notes=snap.docs.map(d=>{const x={id:d.id,...d.data()};const m=LEGACY[x.area];if(m)x.area=m[0];if(x.color&&!KC.some(c=>c[0]===x.color))x.color="";return x});''')
rep('''meetings=snap.docs.map(d=>({id:d.id,...d.data()}));''',
    '''meetings=snap.docs.map(d=>{const x={id:d.id,...d.data()};if(typeof x.date!=="string"||!/^\\d{4}-\\d\\d-\\d\\d$/.test(x.date))x.date="";if(typeof x.time!=="string"||!/^\\d\\d:\\d\\d$/.test(x.time))x.time="";return x});''')
