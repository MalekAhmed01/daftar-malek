# One shared client with work on it, for t_shared_work.py and t_shared_review.py.
from shared_world import *
import datetime
DAY = lambda n: (testclock.today() + datetime.timedelta(days=n)).isoformat()

class Client(World):
    def __init__(self, p, name="عميل أول"):
        super().__init__(p); self.c = self.client(name)
        self.ids = {m["name"]: m["id"] for m in self.db.rpc(self.nour, "project_state", p_project=self.c)["members"]}
    def items(self): return {i["title"]: i for i in self.db.rpc(self.nour, "project_state", p_project=self.c)["items"]}
    def add(self, title, who=("نور",), kind="video", due=None, by=None):
        i = new(); self.db.rpc(by or self.nour, "project_item_save", p_project=self.c, p_id=i, p_kind=kind, p_title=title, p_assignees=[self.ids[x] for x in who], p_due=due); return i
    def at(self, who, **k): pg = self.open(who, "#/shared/" + self.c, **k); sees(pg, "الفيديوهات"); return pg
row = lambda pg, t: pg.locator(".sh-items li", has_text=t)
heading = lambda pg, t: until(pg, "t=>[...document.querySelectorAll('#sh h2')].some(h=>h.innerText.includes(t))", t)
