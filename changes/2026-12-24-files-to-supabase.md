- **A place in Supabase for library files and countdown pictures, and the copy into it (#45, step 5, the database half).** `supabase/beta/storage.sql`: one private bucket,
  20 MB a file, each account in its own folder, a name is written once. `sb_backup.py import` copies the files too and checks each one by downloading it again;
  `backup`, `compare` and `restore` cover them, with hashes in the manifest. `delete_my_account()` refuses while the account has files. The page does not use the bucket yet.

no news: the page does not show anything new yet
