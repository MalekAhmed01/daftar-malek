"""One clock for every test: today's date in Cairo, always at 12:00 Cairo time, whatever zone the machine is in.

The app changes with the hour (the end-of-day sheet opens by itself from 21:00 to 05:00 and covers the page),
so without this the suite passes at noon and fails in the evening. Time still runs after install(); only the
starting point is fixed. Fixtures are dated relative to the day they were generated, so fresh() regenerates
them when the day has changed or make_fixtures.py was edited. Tests must take "today" from today() here,
never from datetime.date.today(), which is the machine's date.
"""
import testcsp  # noqa: F401  (pages are served under their policy, see testcsp.py)
import datetime, os, subprocess, sys, zoneinfo
S = os.path.dirname(os.path.abspath(__file__))
TZ = "Africa/Cairo"
ZONE = zoneinfo.ZoneInfo(TZ)

def today():
    return datetime.datetime.now(ZONE).date()

def noon():
    return datetime.datetime.combine(today(), datetime.time(12, 0), tzinfo=ZONE)

def install(ctx, sw=False):
    """Call right after browser.new_context(..., timezone_id=testclock.TZ).
    The page's offline worker is not registered unless sw=True: its requests do not pass the test's fake servers,
    so on the fake github.io pages it would fetch the real site (t_offline.py tests it on a local server)."""
    ctx.clock.install(time=noon())
    if not sw: ctx.add_init_script("if('serviceWorker' in navigator)navigator.serviceWorker.register=()=>Promise.resolve()")

def fresh():
    """Regenerate tests/db_live when it is missing, was made on another day, or is older than make_fixtures.py."""
    stamp = os.path.join(S, "db_live", "made_on.txt"); gen = os.path.join(S, "make_fixtures.py")
    try: made = open(stamp).read().strip(); stale = os.path.getmtime(stamp) < os.path.getmtime(gen)
    except OSError: made, stale = "", True
    if stale or made != today().isoformat():
        subprocess.run([sys.executable, gen], check=True, stdout=subprocess.DEVNULL)
