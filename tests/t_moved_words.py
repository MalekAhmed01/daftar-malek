# 26 Dec 2026 (#45): the second half of t_moved_notebook.py: words, windows and names on a closed notebook. Two files, so they run side by side.
import runpy, sys
sys.argv = ["t_moved_notebook.py", "WORDS"]
runpy.run_path("t_moved_notebook.py", run_name="__main__")
