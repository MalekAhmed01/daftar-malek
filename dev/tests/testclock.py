"""One clock for every test: the real date, always at 12:00 Cairo time.

The app changes with the hour (the end-of-day sheet opens by itself from 21:00 to 05:00 and covers the page),
so without this the suite passes at noon and fails in the evening. Time still runs after install(); only the
starting point is fixed. Fixtures are dated relative to the day they were generated, so fresh() regenerates
them when the day has changed.
"""
import datetime, os, subprocess, sys
S = os.path.dirname(os.path.abspath(__file__))
TZ = "Africa/Cairo"

def noon():
    return datetime.datetime.combine(datetime.date.today(), datetime.time(12, 0))

def install(ctx):
    """Call right after browser.new_context(..., timezone_id=testclock.TZ)."""
    ctx.clock.install(time=noon())

def fresh():
    """Regenerate tests/db_live when it is missing or was made on another day."""
    stamp = os.path.join(S, "db_live", "made_on.txt")
    try: made = open(stamp).read().strip()
    except OSError: made = ""
    if made != datetime.date.today().isoformat():
        subprocess.run([sys.executable, os.path.join(S, "make_fixtures.py")], check=True, stdout=subprocess.DEVNULL)
