# 26 Dec: a note can be tied to one client (#26): chosen in the note, listed on the client's card, and it follows a rename.
from harness import *

SEL = "#kmodal select[data-kclient]"
CARD = "article.proj:has([data-cladd='Acme'])"

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(390, 844, **kw) as pg:
        pg.tab("notes")
        nid = pg.evaluate("notes.find(n=>!n.resolved&&!n.items).id")
        pg.evaluate("i=>kOpen(i)", nid)
        ok(pg.locator(SEL).count() == 1 and pg.locator(SEL).input_value() == "", "a note offers «no client» first")
        pg.locator(SEL).select_option("Acme")
        ok(until(pg, f"notes.find(n=>n.id==='{nid}').client==='Acme'"), "choosing a client saves it on the note")
        pg.click("#kmodal [data-kmclose]")
        ok("Acme" in pg.locator(f".kcard[data-nid='{nid}'] .k-labs").inner_text(), "the card says whose note it is")

        pg.tab("clients")
        ok(pg.locator(CARD + f" [data-clnote='{nid}']").count() == 1, "and it is listed on the client's card")
        pg.locator(CARD + f" [data-clnote='{nid}']").click()
        ok(not pg.locator("#kmodal").is_hidden() and pg.locator(SEL).input_value() == "Acme", "a press opens it there")
        pg.click("#kmodal [data-kmclose]")

        pg.locator(CARD + " [data-clnew]").click()
        ok(pg.locator("#kc select[data-kclient]").input_value() == "Acme", "a new note from the card starts tied to the client")
        pg.keyboard.type("متابعة المكالمة"); pg.click("#kc [data-kcclose]")
        ok(until(pg, "notes.some(n=>n.client==='Acme'&&n.text==='متابعة المكالمة')"), "it is saved with the client")
        ok(until(pg, "view==='clients'") and "متابعة المكالمة" in pg.locator(CARD).inner_text(), "and the client's page is back, with the new note on it")

        pg.locator(CARD + " [data-cledit]").click(); pg.fill("#cl-name", "Acme Two"); pg.click(".cl-form [type=submit]")
        ok(until(pg, f"notes.find(n=>n.id==='{nid}').client==='Acme Two'"), "renaming the client takes its notes along")

        pg.tab("notes"); pg.evaluate("i=>kOpen(i)", nid); pg.locator(SEL).select_option("")
        ok(until(pg, f"notes.find(n=>n.id==='{nid}').client===''"), "and the tie can be taken off")
        ok(not pg.errs, f"no script errors {pg.errs[:2]}")
with page(1280, 800) as pg:   # a wide screen: the note must not squeeze the client's page into a strip beside it
    pg.tab("notes"); nid = pg.evaluate("notes.find(n=>!n.resolved&&!n.items).id"); pg.evaluate("i=>kOpen(i)", nid); pg.locator(SEL).select_option("Acme"); pg.click("#kmodal [data-kmclose]")
    pg.tab("clients"); w = pg.evaluate("document.querySelector('#view').offsetWidth"); pg.locator(CARD + f" [data-clnote='{nid}']").click()
    ok(pg.evaluate("document.querySelector('#view').offsetWidth") == w, "opening a note leaves the client's page as wide as it was")
    ok(pg.locator("#kmodal .kmod").is_visible() and pg.locator("#kmodal .kmod").bounding_box()["width"] > 300, "and the note is readable over it")
    pg.click("#kmodal [data-kmclose]")
for build in (None, SB_BUILD):
    with page(390, 844, **({"build": build} if build else {})) as pg:   # what the review found
        pg.tab("notes"); nid = pg.evaluate("notes.find(n=>!n.resolved&&!n.items).id")
        pg.tab("clients"); pg.locator(CARD + " [data-clnew]").click(); pg.click(f".kcard[data-nid='{nid}'] .k-text")
        pg.wait_for_timeout(600); ok(pg.evaluate("view") == "notes", "a press elsewhere with the new note open stays in the notes, not back to the client")
        pg.evaluate("i=>kOpen(i)", nid); pg.locator(SEL).select_option("Acme"); pg.click("#kmodal [data-kmclose]")
        pg.tab("clients"); pg.locator(CARD + f" [data-clnote='{nid}']").click()
        pg.evaluate("i=>{notes.find(n=>n.id===i).text='من جهاز تاني';render()}", nid)
        ok(until(pg, "kmD.text==='من جهاز تاني'"), "a note open on the client's page takes what another device wrote")
        pg.click("#kmodal [data-kmclose]")
        ok(pg.evaluate("document.activeElement.dataset.clnote||''") == nid, "closing it gives the focus back to its line")
        pg.locator(CARD + f" [data-clnote='{nid}']").click(); pg.locator("#kmodal [data-ntask]").click()
        ok(pg.input_value("#f-client") == "Acme" and pg.input_value("#f-area") == "work", "a task made from the note is the client's too")
        pg.keyboard.press("Escape")
        pg.evaluate("menuHide.add('notes');render()")
        ok(pg.locator(".cl-notes").count() == 0, "with the notes hidden from the menu, the card does not offer them")
        ok(not pg.errs, f"no script errors {pg.errs[:2]}")
# the review of #239
for build in (None, SB_BUILD):
    with page(390, 844, **({"build": build} if build else {})) as pg:
        pg.evaluate("Promise.all([['cA',{name:'شركة أ',mode:'package',target:8,since:'2026-12-01'}],['cB',{name:'شركة ب'}],['cC',{name:'شركه أ'}],['cD',{name:'شركة د',mode:'package',target:4,since:'2026-11-01'}]].map(([i,d])=>db.collection('clients').doc(i).set({createdAt:1,target:null,since:'',...d})))"); until(pg, "clients.some(c=>c.name==='شركة د')")
        pg.evaluate("Promise.all(['شركة أ','شركة ب','شركه أ','شركة د'].map((c,i)=>db.collection('tasks').doc('ct'+i).set({title:'شغل',area:'work',pri:'blue',status:'open',planDate:'',createdAt:1,client:c})))"); until(pg, "tasks.some(t=>t.id==='ct3')"); pg.tab("clients")   # a client with no open work is folded away
        # an empty box left open for one client does not take the words about another
        pg.evaluate("kNewFor('شركة أ')"); until(pg, "kc.open"); pg.evaluate("goView('clients')"); pg.evaluate("kNewFor('شركة ب')"); ok(pg.evaluate("[kc.open,kc.client,kc.back]") == [True, "شركة ب", "clients"], "the new note is for the client that was pressed: %s" % pg.evaluate("[kc.open,kc.client,kc.back]"))
        pg.evaluate("goView('clients')"); pg.evaluate("goView('notes')"); ok(not pg.evaluate("kc.open"), "an empty box does not wait, tied to a client, for a note about something else")
        pg.evaluate("kNewFor('شركة أ')"); pg.keyboard.type("كلام لم يُحفظ"); pg.evaluate("goView('clients')"); pg.evaluate("kNewFor('شركة ب')"); ok(pg.evaluate("[kc.client,kc.text]") == ["شركة أ", "كلام لم يُحفظ"], "one with words stays as it is"); pg.evaluate("kcClose()"); until(pg, "!kc.open"); pg.tab("clients")
        def rename(a, b):
            pg.evaluate("a=>{clOpen=clEdit=a;clMode='';render()}", a); pg.fill("#cl-name", b); pg.locator("form[data-clsave2] button[type=submit]").click(); pg.wait_for_timeout(700)
        rename("شركه أ", "شركة أ"); c = pg.evaluate("clients.filter(c=>c.name==='شركة أ')"); ok(len(c) == 1 and (c[0]["mode"], c[0]["target"], c[0]["since"]) == ("package", 8, "2026-12-01"), "a second spelling joins the client: its package stays: %s" % c)
        rename("شركة د", "شركة أ"); c = pg.evaluate("clients.filter(c=>/أ|د/.test(c.name)).map(c=>[c.name,c.target])"); ok(sorted(c) == [["شركة أ", 8], ["شركة د", 4]] and "باكدج" in pg.inner_text("#toast"), "two packages are not joined: %s %s" % (c, pg.inner_text("#toast"))); pg.evaluate("clEdit=null;render()")
        # notes that have not come
        pg.evaluate("()=>{arrived.notes=false;notes=[];clOpen='شركة ب';render()}"); ok("لا ملاحظات بعد" not in pg.inner_text("#view") and "التحميل" in pg.inner_text(".cl-notes >> nth=0"), "notes that have not come are not «none»"); rename("شركة ب", "شركة ج"); ok(pg.evaluate("clients.some(c=>c.name==='شركة ب')") and "الملاحظات" in pg.inner_text("#toast"), "and no new name before they come: " + pg.inner_text("#toast"))
        pg.evaluate("()=>{arrived.notes=true}"); pg.evaluate("db.collection('trash').doc('tr1').set({kind:'note',id:'x',oid:'nz',data:{text:'قديمة',client:'شركة ب'},subs:[],title:'',deletedAt:Date.now()})") if False else pg.evaluate("toTrash('note',{id:'nz',text:'قديمة',client:'شركة ب'},[])"); until(pg, "trash.some(x=>x.oid==='nz')"); rename("شركة ب", "شركة ج"); ok(until(pg, "trash.find(x=>x.oid==='nz').data.client==='شركة ج'"), "a note in the bin gets the new name too")
        ok(not pg.errs, f"no script errors {pg.errs[:2]}")
done()
