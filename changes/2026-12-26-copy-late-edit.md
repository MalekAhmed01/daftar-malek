- **The copy into an account notices an edit that arrives while it runs (#45).** `sb_backup.py import` asked GitHub for the newest commit only at the start, so an edit that reached GitHub
  during the copy still ended in `PASS`. It asks again at the end, and says to run `git pull` and repeat. The dry run also says that a copy is old before it names the rows that cannot be stored.

no news: only the copy tool changed
