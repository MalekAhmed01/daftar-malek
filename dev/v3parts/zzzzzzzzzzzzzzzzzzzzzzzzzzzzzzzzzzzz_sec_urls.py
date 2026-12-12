# 12 Dec 2026 (review 1.10): the Apps Script addresses for the calendar (settings/calendar) and for sleep (settings/sleepcal)
# were checked only when typed in the calendar form. Read back from the data repo they were used as they were, and the secret key
# was POSTed to them: a stale or tampered settings.json sent the key to another host on every meeting sync / daily sheet.
# Now the same prefix check runs when the setting is READ. A wrong address is ignored (calendar = not linked, sleep = the built-in
# address); the stored setting is not rewritten.
before_section(r'''const okScriptUrl=u=>typeof u==="string"&&(u.startsWith("https://script.google.com/")||u.startsWith("https://script.googleusercontent.com/"));''')
rep('''calCfg=cc&&cc.data().url?cc.data():null;''', '''calCfg=cc&&okScriptUrl(cc.data().url)?cc.data():null;''')
# the sleep code is only in the builds that carry it (_slr from the sleepcal part: trial build and the owner's own copy)
_slr('''slCfg={url:x.url||SL_URL,key:x.key||""}''', '''slCfg={url:okScriptUrl(x.url)?x.url:SL_URL,key:x.key||""}''')
