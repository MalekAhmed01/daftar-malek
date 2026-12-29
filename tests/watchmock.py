# YouTube and Spotify as t_watch_listen and t_watch_review see them, and the steps both use.
import base64, sys
from harness import *

YT = "M7lc1UVf-VE"
V = ["aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"]
PL = "PLBCF2DAC6FFB574DE"
SP = "4uLU6hMCjMI75M1A2tKUQC"
PRIVATE = "0000000000000000000000"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEElEQVR4nGPwz44CIgYIBQAeEgRR3go1IgAAAABJRU5ErkJggg==")
# a player that keeps what it was told and says what the test asks it to say
FRAME = """<!doctype html><button style="width:100%;height:100%">player</button><script>
const q=new URLSearchParams(location.search),L=q.get('listType')?""" + json.dumps(V) + """:null;
window.got=[];window.s={muted:false,volume:100,playbackRate:1,currentTime:+q.get('start')||0,duration:600,playerState:-1};let idx=0;
window.say=o=>{Object.assign(s,o||{});if(L){if(o&&o.playlistIndex!=null)idx=o.playlistIndex;Object.assign(s,{playlist:L,playlistIndex:idx,videoData:{video_id:L[idx]}})}
  parent.postMessage(JSON.stringify({event:'infoDelivery',info:s}),'*')};
addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.event!=='command'){say();return}
  got.push([m.func,m.args]);const a=m.args[0];
  if(m.func==='mute')s.muted=true;if(m.func==='unMute')s.muted=false;if(m.func==='setVolume'&&!localStorage.deaf)s.volume=a;   // deaf: a phone, whose volume cannot be set
 if(m.func==='setPlaybackRate')s.playbackRate=a;
  if(m.func==='seekTo')s.currentTime=a;if(m.func==='playVideo')s.playerState=1;if(m.func==='pauseVideo')s.playerState=2;
  if(m.func==='cuePlaylist'||m.func==='loadPlaylist'){idx=a.index;s.currentTime=a.startSeconds;s.playerState=m.func==='loadPlaylist'?1:5}
  if(m.func==='cueVideoById'||m.func==='loadVideoById'){s.currentTime=a.startSeconds;s.playerState=m.func==='loadVideoById'?1:5}
  say()})
</script>"""
SPFRAME = "<!doctype html><button style='width:100%;height:80px'>spotify</button>"
loads = []

def outside(pg):
    """YouTube and Spotify as the tests see them"""
    ctx = pg.context
    def yt_about(r):
        listed = "playlist" in r.request.url
        r.fulfill(status=200, headers={"access-control-allow-origin": "*"}, content_type="application/json",
                  body=json.dumps({"title": "A whole list" if listed else "One talk", "author_name": "A channel",
                                   "thumbnail_url": "https://i.ytimg.com/vi/%s/hqdefault.jpg" % V[0]}))
    ctx.route("https://www.youtube.com/oembed**", yt_about)
    ctx.route("https://open.spotify.com/oembed**", lambda r: r.fulfill(status=404, headers={"access-control-allow-origin": "*"}, body="") if PRIVATE in r.request.url else r.fulfill(status=200, headers={"access-control-allow-origin": "*"},
              content_type="application/json", body=json.dumps({"title": "A <b>song</b>", "thumbnail_url": "https://image-cdn-fa.spotifycdn.com/image/ab12"})))
    for host in ("https://i.ytimg.com/**", "https://image-cdn-fa.spotifycdn.com/**"):
        ctx.route(host, lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    ctx.route("https://www.youtube.com/embed**", lambda r: (loads.append(r.request.url), r.fulfill(status=200, content_type="text/html", body=FRAME)))
    ctx.route("https://open.spotify.com/embed/**", lambda r: (loads.append(r.request.url), r.fulfill(status=200, content_type="text/html", body=SPFRAME)))

def stored(pg, js):
    for _ in range(80):
        if js(): return True
        pg.wait_for_timeout(150)
    return False
rows = lambda pg, c="watch": pg.gh.load_json(c)
frames = lambda pg: pg.evaluate("document.querySelectorAll('iframe.wv-frame').length")
def player(pg):
    """the frame of the player, once it listens"""
    for _ in range(80):
        for f in pg.frames:
            try:
                if "youtube.com/embed" in f.url and f.evaluate("window.got!==undefined"): return f
            except Exception: pass
        pg.wait_for_timeout(100)
    raise AssertionError("no player")
def add(pg, words, lst=None):
    """through the window: the link, and the list it goes to (made when it is not there yet; "" is none)"""
    if not pg.locator("#wv-url:visible").count(): pg.click("#view [data-wv-add]")
    if lst is not None:
        chip = pg.locator("#wv-ov [data-wv-pick='']") if lst == "" else pg.locator("#wv-ov [data-wv-pick]", has_text=lst)
        if chip.count(): chip.first.click()
        else: pg.click("#wv-ov [data-wv-newin]"); pg.fill("#wv-newlist", lst); pg.press("#wv-newlist", "Enter"); until(pg, "!document.querySelector('#wv-newlist')")
    pg.fill("#wv-url", words); pg.press("#wv-url", "Enter")
def menu(pg, vid, act):
    """a line of a card's «more» menu"""
    until(pg, f"document.querySelector(\"#view [data-wv-menu='{vid}']\")")
    at = pg.locator(card(pg, vid) + " [data-wv-menu]")
    (at if at.count() else pg.locator(f"#view [data-wv-menu='{vid}']")).first.click(); pg.click(f".pop [data-wv-{act}]")
def card(pg, vid): return f"#view .wv-card:has([data-wv-open='{vid}'])"
def open_(pg, vid):
    # a pinned one has no card on the first page: it is opened from the pinned shelf
    until(pg, f"document.querySelector(\"#view [data-wv-open='{vid}']\")")
    at = pg.locator(f"#view .wv-card [data-wv-open='{vid}']")
    (at if at.count() else pg.locator(f"#view [data-wv-open='{vid}']")).first.click()
    until(pg, "document.querySelector('#wv-player:not([hidden]) iframe.wv-frame')")
def box(pg, sel): return pg.locator(sel).first.bounding_box()
def apart(a, b): return a["x"] + a["width"] <= b["x"] + 1 or b["x"] + b["width"] <= a["x"] + 1 or a["y"] + a["height"] <= b["y"] + 1 or b["y"] + b["height"] <= a["y"] + 1
def over_slot(pg):
    return until(pg, """(()=>{const s=document.querySelector('#view .wv-slot'),p=document.querySelector('#wv-player');if(!s||!p||p.hidden)return false;
      const a=s.getBoundingClientRect(),b=p.getBoundingClientRect();return Math.abs(a.x-b.x)<2&&Math.abs(a.y-b.y)<2&&Math.abs(a.width-b.width)<2&&Math.abs(a.height-b.height)<2})()""")

# a list with three videos, for the tests of going between the pages
W = ["w" + v for v in V]; LID = "l" + PL; EMBED = "https://www.youtube.com/embed**"
def seed(pg, **more):
    """a list «ق» with two videos, and one that is finished"""
    outside(pg); rowsJs = {"c_a": {"kind": "shelf", "title": "ق", "order": 1, "addedAt": 1}, **{W[i]: {"ytId": V[i], "title": "فيديو %d" % i, "channel": "c", "list": "c_a", "done": i == 2, "pos": 0, "dur": 600, "addedAt": 10 - i, "openedAt": 0} for i in range(3)}}
    for k, v in more.items(): rowsJs.setdefault(k, {}).update(v)
    pg.evaluate("r=>Promise.all(Object.entries(r).map(([k,v])=>db.collection('watch').doc(k).set(v)))", rowsJs); until(pg, "watchList.length>=3&&wvLists.length>0&&!db.busy()")
def note(pg, i): return rows(pg, "notes").get("n" + W[i], {}).get("text")
def go(pg, at): pg.evaluate("a=>wvGo(a)", at); pg.wait_for_timeout(150)
def item(pg, i): go(pg, "item/" + W[i]); until(pg, "document.querySelector('#view .wv-box .cm-content')"); return player(pg)
hash_ = lambda pg: pg.evaluate("location.hash")
def held(pg):
    """YouTube's frame does not answer until let()"""
    got = []; pg.context.unroute(EMBED); pg.context.route(EMBED, lambda r: got.append(r))
    def let():
        pg.context.unroute(EMBED); pg.context.route(EMBED, lambda r: r.fulfill(status=200, content_type="text/html", body=FRAME))
        for r in got:
            try: r.fulfill(status=200, content_type="text/html", body=FRAME)
            except Exception: pass
    return let
told = lambda pg: [n for n, a in player(pg).evaluate("got")]
def run(*parts):
    """each part on a page of its own in an account; a name after the file's name runs only that part. (part, (w, h)) opens its own page"""
    only = sys.argv[1:]
    for x in parts:
        f, a = x if isinstance(x, tuple) else (x, None)
        if only and f.__name__ not in only: continue
        try:
            if a is not None: f(*a)
            else:
                with page(1280, 800, build=SB_BUILD) as pg: f(pg)
        except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e)[:260]))
    done()
