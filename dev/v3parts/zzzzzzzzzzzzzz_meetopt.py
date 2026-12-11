# 19 Nov, friend feedback F4 (mwarith25, beta): «لما بكتب ميتنج او انترفيو مثلا بيحدد انها ميتنج واجباري اني احط معاد، عايزينها اختيارية».
# A word like ميتنج / انترفيو / كول with no time no longer blocks the quick box. The time is optional:
# with a time (typed «الساعة 5» or picked in the box) it is still saved as a meeting; without one it is added as a normal task,
# and day words («بكره»، «الخميس») or the date picked in the box set its day. «!» makes it red like any task.
before_section(r'''const meetFull=s=>{const m=parseMeet(s);return m&&!m.partial?m:null};''')
rep('''qaBang(title)&&!parseMeet(title.replace(/[!！]/g,""))''', '''qaBang(title)&&!meetFull(title.replace(/[!！]/g,""))''')
rep('''if(pd&&rest&&!parseMeet(title)){qaDay=pd;title=rest}''', '''if(pd&&rest&&!meetFull(title)){qaDay=pd;title=rest}''')
rep('''    if(!tv){inp.value=title;toast("اختار ساعة الميتنج الأول، أو اكتبها: «بكره الساعة 5»");const q=$("#qm-time");if(q)q.focus();return}
    mt={title:mt.title,date:dv||mt.date,time:pmFix(dv||mt.date,tv)}}''',
'''    if(!tv){mt=null;if(qaState.d)qaDay=qaState.d}
    else mt={title:mt.title,date:dv||mt.date,time:pmFix(dv||mt.date,tv)}}''')
rep('''<span class="qm-need">اختار الساعة:</span>''', '''<span class="qm-need">الساعة (اختياري):</span>''')
rep('''data-qmsave="1">سجّل الميتنج</button>''', '''data-qmsave="1">ضيف</button><span class="qm-to">من غير ساعة هيتضاف تاسك عادي، وبالساعة هيتسجل ميتنج.</span>''')
