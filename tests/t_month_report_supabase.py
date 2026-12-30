# the Supabase copy of t_month_report.py
import sys, runpy
from harness import SB_BUILD
sys.argv=["t_month_report.py",SB_BUILD]
runpy.run_path("t_month_report.py",run_name="__main__")
