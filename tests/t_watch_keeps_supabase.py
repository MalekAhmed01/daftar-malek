# 26 Dec 2026: t_watch_keeps.py again, on an account (Supabase) instead of the GitHub store.
import os, runpy, sys
os.environ["DAFTAR_BUILD"] = "beta_full.html"; sys.argv = ["t_watch_keeps.py", "beta_full.html"]
runpy.run_path("t_watch_keeps.py", run_name="__main__")
