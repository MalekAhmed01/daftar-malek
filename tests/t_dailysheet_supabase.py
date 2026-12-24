# 24 Dec 2026 (#45): t_dailysheet.py again, on an account (Supabase) instead of the GitHub store.
import os, runpy, sys
os.environ["DAFTAR_BUILD"] = "beta_full.html"; sys.argv = ["t_dailysheet.py", "beta_full.html"]
runpy.run_path("t_dailysheet.py", run_name="__main__")
