# the Supabase copy of t_month_step.py
import sys, runpy
from harness import SB_BUILD
sys.argv=["t_month_step.py",SB_BUILD]
runpy.run_path("t_month_step.py",run_name="__main__")
