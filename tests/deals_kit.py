# Shared by t_deals.py and t_deals_renew.py (#167). All names and numbers are invented.
from harness import *
import datetime
D=testclock.today()
def day(n): return (D+datetime.timedelta(days=n)).isoformat()
def put(pg,col,id,d): pg.evaluate("([c,i,d])=>db.collection(c).doc(i).set(d)",[col,id,d])
def task(title,client,**k): return {"title":title,"area":"work","kind":"","pri":"blue","client":client,"stage":"","due":"","notes":"","status":"open","planDate":"","createdAt":1,"doneAt":None,"doneDate":None,**k}
def num(pg,k,deal=None): return pg.inner_text((f'[data-dl="{deal}"] ' if deal else ".dl:visible ")+f'[data-n="{k}"]').strip()
def nums(pg,deal=None): return [num(pg,k,deal) for k in ("done","left","paid","due")]
def saved(pg,col): return pg.evaluate("c=>((db.files[c]||{}).docs)||{}",col)
def sent(pg): ok(until(pg,"!db.busy()",15000),"everything was sent")
def fill(pg,count,start,end,price="",bdone=None,bpaid=None,cur=None):
    pg.fill("#dl-count",str(count)); pg.fill("#dl-start",start); pg.fill("#dl-end",end); pg.fill("#dl-price",str(price))
    if cur: pg.select_option("#dl-cur",cur)
    if bdone is not None: pg.fill("#dl-bdone",str(bdone))
    if bpaid is not None: pg.fill("#dl-bpaid",str(bpaid))
def save(pg): pg.click('#dl-form button[type=submit]'); return until(pg,"!document.querySelector('#dl-form')")
def undo(pg): pg.evaluate("document.querySelector('#toast .toast-undo').click()")
def card(pg,name): return pg.locator(".proj",has=pg.locator(f'[data-fold="cl:{name}"]'))
