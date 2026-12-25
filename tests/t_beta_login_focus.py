# 25 Dec 2026: the sign-in screen put the cursor in the email field a moment after it opened, also when the person (or a password manager) was already
# in the password field: the password then went into the email field, in plain sight.
from beta_harness import *
user("sara@example.com", "pass-a-123")
def keeps(ctx):
    ctx.add_init_script("new MutationObserver((_,o)=>{const p=document.getElementById('bt-pw');if(p){o.disconnect();p.focus()}}).observe(document,{childList:true,subtree:true})")
    pg = open_page(ctx); pg.wait_for_selector("#bt-login"); pg.wait_for_timeout(400)
    ok(pg.evaluate("document.activeElement.id") == "bt-pw", "someone already in the password field stays there: " + pg.evaluate("document.activeElement.id"))
def starts(ctx):
    pg = open_page(ctx); pg.wait_for_selector("#bt-login"); pg.wait_for_timeout(400)
    ok(pg.evaluate("document.activeElement.id") == "bt-email", "otherwise the cursor starts in the email field")
run_parts((keeps, starts))
