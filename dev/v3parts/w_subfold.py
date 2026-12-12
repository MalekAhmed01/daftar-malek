# 25 Oct: Malek's subtask «لما اخش على اي قسم بلاقي كل الصب تاسك ظاهرين ديما و لازم اني اخفيهم».
# The open/closed state of subtasks (and of a course's lessons in a list) was kept forever in the browser, so every visit
# came back with everything he had ever opened. Now they stay open only while he is on that page:
# going to another page, or opening the notebook again, starts with them all closed.
rep('''let expanded=new Set();try{expanded=new Set(JSON.parse(localStorage.getItem("expanded")||"[]"))}catch(_){}''',
    '''let expanded=new Set();try{localStorage.removeItem("expanded")}catch(_){}
''')
rep('''function goView(k){if(k==="more"){openSide();return}closeSide();''', '''function goView(k){if(k==="more"){openSide();return}closeSide();expanded.clear();''')
rep('''const saveExpanded=()=>{try{localStorage.setItem("expanded",JSON.stringify([...expanded]))}catch(_){}};''', '''const saveExpanded=()=>{};''')
