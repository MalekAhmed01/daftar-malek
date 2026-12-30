# 30 Dec (#280): t_day_sheet.py again, on an account (Supabase) instead of the GitHub store.
import os, runpy, sys
os.environ["DAFTAR_BUILD"] = "beta_full.html"; sys.argv = ["t_day_sheet.py", "beta_full.html"]
runpy.run_path("t_day_sheet.py", run_name="__main__")
