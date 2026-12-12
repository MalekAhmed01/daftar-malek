import sys
src = open(sys.argv[1], encoding="utf8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# three pens like the paper notebook: red = very important, blue = less important, black = can wait
rep('''const PRI=[["red","لازم النهارده"],["yellow","تقدّم فيه"],["blue","تقدّم فيه"],["black","ممكن يتأجل"]];''',
    '''const PRI=[["red","مهم جداً"],["blue","أقل أهمية"],["black","ممكن يتأجل"]];''')
rep('''      <span class="tag p-red"><i class="dot"></i>لازم النهارده</span>
      <span class="tag p-yellow"><i class="dot"></i>تقدّم فيه</span>
      <span class="tag p-blue"><i class="dot"></i>تقدّم فيه</span>
      <span class="tag p-black"><i class="dot"></i>ممكن يتأجل</span>''',
    '''      <span class="tag p-red"><i class="dot"></i>مهم جداً</span>
      <span class="tag p-blue"><i class="dot"></i>أقل أهمية</span>
      <span class="tag p-black"><i class="dot"></i>ممكن يتأجل</span>''')
rep('''data-p="${k}" aria-pressed="false"><i class="dot"></i>${k==="yellow"?"أصفر":k==="blue"?"أزرق":n}</button>''',
    '''data-p="${k}" aria-pressed="false"><i class="dot"></i>${n}</button>''')
rep('''const groups=[["red","لازم يخلص"],["yellow","أصفر"],["blue","أزرق"],["black","لو فضل وقت"]];''',
    '''const groups=[["red","مهم جداً"],["blue","أقل أهمية"],["black","لو فضل وقت"]];''')
# old yellow tasks read as blue until they are saved again
rep('''tasks=snap.docs.map(d=>({id:d.id,...d.data()}));loaded=true;render();''',
    '''tasks=snap.docs.map(d=>{const x={id:d.id,...d.data()};if(x.pri==="yellow")x.pri="blue";return x});loaded=true;render();''')
# new tasks default to blue
rep('''editing=null, edPri="yellow";''', '''editing=null, edPri="blue";''')
rep('''edPri=t?.pri||"yellow";''', '''edPri=t?.pri||"blue";''')
rep('''pri:"yellow",client:p.name''', '''pri:"blue",client:p.name''')
rep('''pri:"yellow",client:"",stage:"",due:"",notes:n.text''', '''pri:"blue",client:"",stage:"",due:"",notes:n.text''')
rep('''pri:p.pri||"yellow"''', '''pri:p.pri||"blue"''')

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok")
