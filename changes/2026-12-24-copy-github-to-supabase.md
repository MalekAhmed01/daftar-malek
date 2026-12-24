- **`sb_backup.py import DATA` copies the GitHub store's data folder into a Supabase account and compares every row (#45).** Dry run by default; nothing is written when any row cannot be stored, or when the account has other rows (`--replace` after saving a copy). It writes down the defaults that live only in the owner's page, and marks the account as not a new user. File and picture contents are not copied yet.

no news: a tool for the day of the move, run by hand
