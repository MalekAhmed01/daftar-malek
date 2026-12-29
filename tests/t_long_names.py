from harness import *
# #148: long and English names on small screens, and the dark background of the account's boxes.
LONG = "مشروع إعادة تصميم الهوية البصرية الكاملة للعميل مع كل القوالب والملفات والصور والفيديوهات القصيرة والطويلة للموسم الجديد"
EN = "Send the first draft of the brand book to the client"
SEED = """async([L,E])=>{const t=(id,x)=>write(id,{area:'work',status:'open',pri:'blue',createdAt:1,...x},true);
  await t('pp',{title:L});await t('s2',{title:'خطوة',parentId:'pp'});await t('p2',{title:'Rebrand'});await t('s1',{title:E,parentId:'p2'})}"""
# where the first letter of a text is, and the box that cuts it
FIRST = """s=>{const w=[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length&&e.textContent.includes('Send the')).map(e=>{
  const tw=document.createTreeWalker(e,4);let n;while(n=tw.nextNode()){const i=n.data.indexOf('Send');if(i>=0){const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+4);const a=r.getBoundingClientRect(),b=e.getBoundingClientRect();return a.left>=b.left-1&&a.right<=b.right+1}}return false});return w}"""
for w in (360, 390):
    with page(w, 740) as pg:
        pg.evaluate(SEED, [LONG, EN]); until(pg, "tasks.some(t=>t.id==='s1')")
        pg.evaluate("goView('project:pp')"); pg.wait_for_timeout(200)
        h = pg.evaluate("document.querySelector('header h1').getBoundingClientRect().height")
        ok(h <= 125 and pg.inner_text("header h1") == LONG, f"{w}: a long project name leaves room for the page, and is all there ({h}px)")
        pg.evaluate("goView('project:p2')"); pg.wait_for_timeout(200)
        ok(pg.evaluate("getComputedStyle(document.querySelector('header h1')).fontSize") == "26px", f"{w}: a short name keeps its size")
        icons = "[...document.querySelectorAll('header button')].filter(b=>b.getClientRects().length).map(b=>b.getBoundingClientRect().bottom)"
        pg.evaluate("goView('project:pp')"); pg.wait_for_timeout(200)
        ok(pg.evaluate("document.querySelector('header h1').getBoundingClientRect().top>=Math.max(..." + icons + ")-2"), f"{w}: a long name has a line of its own under the buttons")
        pg.evaluate("goView('proj')"); pg.wait_for_timeout(200)
        got = pg.evaluate(FIRST, "#view .pj-next"); ok(got and all(got), f"{w}: «next» in English is cut at its end, not at its start {got}")
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), f"{w}: no sideways scroll")
for scheme in ("dark", "light"):
    with page(1000, 800, scheme=scheme, build=SB_BUILD) as pg:
        pg.evaluate("btAccount()"); pg.wait_for_selector(".welcome")
        got = pg.evaluate("(()=>{const d=document.createElement('i');d.style.background='var(--ct-scrim)';document.body.append(d);const a=getComputedStyle(d).backgroundColor;d.remove();return [getComputedStyle(document.querySelector('.welcome')).backgroundColor,a]})()")
        ok(got[0] == got[1], f"{scheme}: behind the account's boxes is the same shade as behind every window {got}")
done()
