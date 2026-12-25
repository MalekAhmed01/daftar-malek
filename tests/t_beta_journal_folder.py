# The journal's Obsidian folder in an account (Supabase): what the review of #190 found there (25 Dec 2026).
from harness import SELECT_ALL, TO_END  # noqa: F401
from beta_harness import *
import journal_kit as K
A = user("sara@example.com", "pass-a-123"); B = user("omar@example.com", "pass-b-456")
def start(ctx):
    sb.put(A, "journal", TODAY, {"d": TODAY, "text": "سطر أول", "at": 1000}); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.on("dialog", lambda d: d.accept()); return pg
def link(pg):
    pg.evaluate(K.FS); pg.evaluate("async()=>{vault=window.__vault;vaultOk=true}")
FILE = "async d=>{try{return (await vaultRead(jPath(d),true)||{}).text||''}catch(e){return ''}}"

def answer_with_nothing_new(ctx):
    """a day waits for its file; the server's answer brings nothing new"""
    pg = start(ctx); pg.evaluate("d=>localStorage.setItem('beta:'+J_WAIT,JSON.stringify([d]))", TODAY); sb.hold = lambda m, p, q: m == "GET" and "col=eq.journal" in q; pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db&&db.files.journal"); link(pg); until(pg, lambda: sb.held); pg.wait_for_timeout(500); ok(pg.evaluate(FILE, TODAY) == "" and pg.evaluate("jWait.size") == 1, "setup: the day waits for the server"); sb.release()
    ok(until(pg, lambda: "سطر أول" in pg.evaluate(FILE, TODAY)), "then its file is written, although nothing changed")

def logout(ctx):
    pg = start(ctx); pg.evaluate("goView('journal')"); link(pg); pg.click("#j-text"); pg.keyboard.press(TO_END); pg.keyboard.type(" وكمان"); until(pg, lambda: pg.evaluate("idbGet(J_FILES).then(r=>Object.keys(r||{}).length)") == 1)
    pg.evaluate("idbSet(VKEY,'folder')"); pg.evaluate("goView('today')"); until(pg, lambda: not pg.evaluate("db.busy()")); pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.click('[data-bt="logout"]'); pg.wait_for_selector("#bt-login")
    ok(pg.evaluate("Promise.all([idbGet(J_FILES),idbGet(VKEY)])") == [None, None], "logout: neither the folder nor the text of its files stays in the browser")
    pg.evaluate("async a=>{await idbSet(VKEY,'folder');await idbSet(V_OF,a)}", A); pg.reload(); pg.wait_for_selector("#bt-login"); login(pg, "omar@example.com", "pass-b-456"); pg.evaluate("goView('journal')")
    ok(until(pg, lambda: pg.evaluate("idbGet(VKEY)") is None) and pg.evaluate("vault") is None, "another account does not get the first one's folder")

def account_deleted(ctx):
    pg = start(ctx); pg.evaluate("async()=>{await idbSet(VKEY,'folder');await idbSet(J_FILES,{x:{t:'نص',m:1}})}"); pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.click('[data-bt="del"]'); pg.fill("#bt-delw", "امسح"); pg.click('[data-bt="del-go"]')
    ok(until(pg, lambda: "اتمسحت" in pg.inner_text("body")) and until(pg, lambda: pg.evaluate("Promise.all([idbGet(J_FILES),idbGet(VKEY)])") == [None, None]), "the account is deleted: so are the folder and its files' text")

run_parts((answer_with_nothing_new, logout, account_deleted))
