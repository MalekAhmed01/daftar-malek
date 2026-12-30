# 30 Dec 2026: t_five_a_day.py again, on an account (Supabase) instead of the GitHub store.
import os, runpy, sys
os.environ["DAFTAR_BUILD"] = "beta_full.html"; sys.argv = ["t_five_a_day.py", "beta_full.html"]
runpy.run_path("t_five_a_day.py", run_name="__main__")
