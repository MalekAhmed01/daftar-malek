# Shared by t_content_safety and t_content_devices: three invented videos and scripts, and small helpers.
import json
from harness import until

V = {"a": {"title": "ألف", "status": "idea", "order": 0, "f": {}, "createdAt": 1},
     "b": {"title": "باء", "status": "idea", "order": 100, "f": {}, "createdAt": 2}}
S = {"a": {"blocks": [{"id": "a1", "t": "p", "x": "ألف واحد"}, {"id": "a2", "t": "p", "x": "ألف اتنين"}], "at": 1},
     "b": {"blocks": [{"id": "b1", "t": "p", "x": "باء واحد"}], "at": 1}}
CFG = {"templates": [{"id": "mine", "name": "قالبي", "blocks": [{"id": "m1", "t": "h", "x": "عنوان"}]},
                     {"id": "two", "name": "التاني", "blocks": [{"id": "m2", "t": "p", "x": "سطر"}]}],
       "defaultTemplate": "mine", "statuses": [{"id": "idea", "name": "فكرة"}, {"id": "mine-st", "name": "حالتي"}]}


def put(pg, name, data):
    pg.gh.put_text(f"data/{name}.json", json.dumps(data, ensure_ascii=False))


def setup(pg, cfg=None):
    put(pg, "videos", V)
    put(pg, "videoscripts", S)
    if cfg:
        put(pg, "config", {**pg.gh.load_json("config"), "content": cfg})
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=a]")


def script(pg, v):
    return [b["x"] for b in pg.gh.load_json("videoscripts").get(v, {}).get("blocks", [])]


def open_(pg, v):
    pg.evaluate(f"ctOpen('{v}')")
    pg.wait_for_selector("#ct-blocks [data-ctbk]")


def sent(pg):
    until(pg, "!db.busy()&&!ctSaveST&&!ctSaveVT", 9000)


def end_of(pg, bid):
    pg.evaluate(f"ctFocusAt('{bid}',null)")
