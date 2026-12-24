- **Two devices saving the same row at the same moment no longer lose an edit (Supabase).** A row is replaced only while its `updated_at` is the one that was read (`sbReplace`), and new rows never overwrite (`sbInsert`); on a miss the row is read again and the edits are applied on top. Text Postgres cannot store (half an emoji, NUL) is cleaned before sending, a row that is still refused holds back only itself, and one waiting section no longer stops updates of the others. (#45)

no news: a fix inside the friends' beta; nothing to find or do differently
