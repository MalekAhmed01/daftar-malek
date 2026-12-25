- **The copy into an account notices an edit that arrives while it runs (#45).** `sb_backup.py import` asked GitHub for the newest commit only at the start, so an edit that reached GitHub
  during the copy still ended in `PASS`. It asks again at the end, and says to run `git pull` and repeat. The dry run also says that a copy is old before it names the rows that cannot be stored,
  and that the old notebook was not closed (no `data/moved.json`). `compare --github` with an old copy of the data repo is no `PASS` any more.

no news: only the copy tool changed
