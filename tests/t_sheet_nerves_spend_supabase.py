# 25 Dec 2026 (#45): t_sheet_nerves_spend.py again, on an account (Supabase) instead of the GitHub store.
import os, runpy, sys
os.environ["DAFTAR_BUILD"] = "beta_full.html"; sys.argv = ["t_sheet_nerves_spend.py", "beta_full.html"]
runpy.run_path("t_sheet_nerves_spend.py", run_name="__main__")
