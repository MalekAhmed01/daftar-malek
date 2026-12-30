# Moving the notebook from GitHub to an account

For the owner of the notebook (#45, steps 7 to 9). Do the steps in order. Each step has one command or one thing to press, and what you should see. **If you see
something else, stop there** and read [When to stop](#when-to-stop). The tool never changes the old notebook, so stopping is safe.

How the tool works, and all its options, are in [development.md](development.md#backup-restore-and-compare-one-account-scriptssb_backuppy-45).

| Word | What it means here |
|---|---|
| the old notebook | the main address, which saves in your private data repo on GitHub |
| the account | the notebook at `/beta/`, with an email and a password (Supabase) |
| the test account | an account only for the rehearsal, with its own email |
| the data repo | the private GitHub repo the old notebook saves in |
| the backups repo | the private GitHub repo where the nightly backup runs |

**How long it takes.** We rehearsed with an invented notebook of 15,600 rows and 58 files (28 MB), on a line of 2 MB a second:

| Command | Time |
|---|---|
| dry run | 5 seconds |
| the copy, with its check | 1 minute 20 seconds |
| the same copy again (nothing to write, all checked) | 40 seconds |
| first backup | 40 seconds |

Every file goes up once and comes down once, so 100 MB more adds about 2 minutes on that line. Most of the day goes to opening each device and looking at each section.
Choose a day when you do not need the notebook for some hours.

## 1. Before the day

Do these on any day. None of them touches your notebook.

### 1.1 The database

In Supabase, open **SQL Editor**. For each file: open it on GitHub, press **Copy raw file**, paste it in a new query, press **Run**.

| Order | File | What you should see |
|---|---|---|
| 1 | `supabase/beta/schema.sql` | `Success. No rows returned` |
| 2 | `supabase/beta/storage.sql` | `Success. No rows returned` |
| 3 | `supabase/beta/storage_test.sql` | a **red error on purpose**, with `ALL PASSED` in its text |
| 4 | `supabase/beta/rls_test.sql` | a **red error on purpose**, with `ALL PASSED` in its text |

- Supabase may ask first, because the files have `drop` and `delete` in them. That is expected: say yes.
- Any other text in 3 or 4, for example `FAILED:`, means it is not right. Stop.
- `must be owner of table objects` in 2: stop, and send the text to Mohamed.
- All four are safe to run again.

Then look at **Storage**. There must be a bucket named `notebook`, and it must not be marked **Public**. In **Storage > Settings** the file size limit must be 20 MB or more.

### 1.2 The nightly backup, with files

The job you have runs an older script (`a6c0cf4`) that does not know about files. **It would stay green and save no file.**

1. Bring the newest code to your computer. No error.

   ```sh
   git -C ~/daftar-malek switch main && git -C ~/daftar-malek pull
   ```

2. Read what changed in the script. It gets your password, so read it before you trust it. Press the space bar for the next page, `q` to leave.

   ```sh
   git -C ~/daftar-malek diff a6c0cf4 origin/main -- scripts/sb_backup.py
   ```

3. Print the commit id to use. You should see 40 letters and digits.

   ```sh
   git -C ~/daftar-malek rev-parse origin/main
   ```

4. In the backups repo, replace `.github/workflows/supabase-backup.yml` with the newest `scripts/templates/supabase-backup.yml`, and put that id in place of
   `REPLACE_WITH_COMMIT_SHA`. Commit it on the default branch.
5. **Actions > supabase backup > Run workflow.** It must be green. Open the step **Back up the account**: the last line says `backed up … rows in … collections`.

### 1.3 Which account gets the notebook

- **It should be empty**, and nobody should use it before the copy. One task in it, or the answer to its welcome form, is enough to make the tool refuse. Step 13 of the rehearsal checks it.
- If you already use an account for the shared clients, that one is fine. Shared clients are kept apart and the copy does not touch them. Do **not** delete that account to empty it.
- Add the test account now: **Authentication > Users > Add user**, with another email and a password. Turn on **Auto Confirm User**.
- Check who can open the Supabase dashboard. Whoever can, can read every account.

### 1.4 What else reads your data on GitHub

Write down every script or assistant on your computer that reads or writes the data repo. After the move it would read old data. For tasks use `scripts/daftar_tasks.py`
([how](development.md#backup-restore-and-compare-one-account-scriptssb_backuppy-45), under «Tasks from the Mac»).

### 1.5 The old notebook must know how to close

On the day you put a small file in the data repo, and the old notebook then takes no more edits, on every device. A device can only do that if it has the
code of 26 December 2026 or later ([how it works](development.md#closing-the-old-notebook-srcjs46_movedjs-45)).

1. Some days before, open the old notebook **once on every device**, online. If a bar says that there is a new version («فيه نسخة جديدة من الدفتر»),
   press its button.
2. Write the list of these devices down. You need it on the day.

## 2. The rehearsal

This is the whole move, into the test account. Do it some days before the real one. It copies your real data, so it is cleaned at the end. The old notebook stays open: do not close it for a rehearsal.

Use one Terminal window for all of it.

1. Say where the folders are. Change the two paths to yours. Nothing is printed. If you have no copy of the data repo on this computer, clone it first.

   ```sh
   APP=~/daftar-malek
   DATA_REPO=~/YOUR-DATA-REPO
   ```

2. Say which project and account. The address and the publishable key are in Supabase, **Project Settings > API**. Nothing is printed.

   ```sh
   export DAFTAR_SB_URL=https://YOUR-PROJECT.supabase.co
   export DAFTAR_SB_KEY=YOUR-PUBLISHABLE-KEY
   export DAFTAR_SB_EMAIL=TEST-ACCOUNT-EMAIL
   ```

3. Type the password of the test account, then Enter. You do not see it while you type.

   ```sh
   read -rs DAFTAR_SB_PASSWORD && export DAFTAR_SB_PASSWORD
   ```

4. Get the newest data. You should see `Already up to date.` or a list of files, and no error.

   ```sh
   git -C "$DATA_REPO" pull
   ```

5. The dry run. It writes nothing.

   ```sh
   python3 "$APP/scripts/sb_backup.py" import "$DATA_REPO/data"
   ```

   The last line must be `dry run: nothing was written. … rows, … of them to add; … files, … of them to add.` **Write down the two numbers.** Above it, the line `files: …, … MB in all`
   is the size: the free plan holds 1 GB for everything, and the rehearsal and the real copy both count while both exist.

   | If you see | Do this |
   |---|---|
   | `completed, cleaned or left out` | nothing: these rows are copied, and it says what was added or left out |
   | `NOTE: the link to Google Calendar is copied too` | nothing: this is why the next step has `--rehearsal` |
   | `NOTE: the old notebook still takes edits` | nothing in the rehearsal. On the day it means that 3.1 was not done |
   | `CANNOT BE STORED`, `too big` | search for that id in the file it names, shorten that note or script in the old notebook, then go back to step 4 |
   | `CANNOT BE STORED`, anything else | stop, and send the line to Mohamed |
   | `in files/, but no row names them` | nothing: files whose library entry you deleted |
   | `NO FILE TO COPY` | open that library file or countdown in the old notebook. Delete it or add it again, then go back to step 4 |
   | `it is not what is on GitHub now` | go back to step 4 |

6. The copy. **Do not forget `--rehearsal`**: without it, a meeting changed in the test account changes your real calendar.

   ```sh
   python3 "$APP/scripts/sb_backup.py" import "$DATA_REPO/data" --apply --rehearsal
   ```

   The last line must be `PASS: no difference`. The table above it shows the same count twice for every collection.

7. The same command again. It must end with `PASS: no difference` again, and must not say `copying`.

   ```sh
   python3 "$APP/scripts/sb_backup.py" import "$DATA_REPO/data" --apply --rehearsal
   ```

8. Open `/beta/` in a **private window** and sign in with the test account. Open the old notebook in another window, beside it. Go through [What to look at](#what-to-look-at).
9. Change something in the account: add a task, edit a note, add a small file to the library. Wait for «اتحفظ» (saved), reload, and see that it is still there.
10. Try a backup with files, and bringing one back. The first command ends with `backed up … rows`.

    ```sh
    python3 "$APP/scripts/sb_backup.py" backup ~/daftar-rehearsal
    ```

    In Supabase, **Storage > notebook**, open the folder with the test account's id, then `files`, and delete one file. Then:

    ```sh
    python3 "$APP/scripts/sb_backup.py" restore ~/daftar-rehearsal --only-missing --apply
    ```

    You should see `files: 1 added, 0 deleted`, and the file opens again in the account.

11. Close the account and open the old notebook. Everything is there, and it still saves. This is what going back looks like.
12. Clean up, in this order:
    - **Storage > notebook**: delete the folder with the test account's id (the id is in **Authentication > Users**). Files first: without the account nobody can reach them.
    - **Authentication > Users**: delete the test account.
    - Delete the copies on your computer. They are your real data. The second one was made by the restore in step 10.

      ```sh
      rm -r ~/daftar-rehearsal
      ```

      ```sh
      rm -r ~/daftar-rehearsal.before-*
      ```

13. Look at the **real** account now, not on the day. This writes nothing.

    ```sh
    export DAFTAR_SB_EMAIL=REAL-ACCOUNT-EMAIL
    ```

    ```sh
    read -rs DAFTAR_SB_PASSWORD && export DAFTAR_SB_PASSWORD
    ```

    ```sh
    python3 "$APP/scripts/sb_backup.py" import "$DATA_REPO/data"
    ```

    - **All** rows are «to add», and nothing is said about an account that is not empty: good.
    - `the account … is not empty`: it names the rows. If you need any of them, use another account. If not, write it down: on the day the copy needs `--replace`, which deletes them.

14. Close this Terminal window.

If all of this went well, choose the day. If one step did not, tell Mohamed which one and what it said, without any of the contents.

## 3. The day

The order matters: close, open every device, copy, compare, publish #234, compare once more.

### 3.1 Close the old notebook

1. Turn off everything from your list in 1.4.
2. Close it. Write the path of your data repo. The last line must end with `main -> main`.

   ```sh
   cd ~/YOUR-DATA-REPO && git pull && echo '{}' > data/moved.json && git add data/moved.json && git commit -m "The notebook moved" && git push
   ```

3. Open the old notebook on **every** device of your list, online. Wait until you see both:
   - the bar «انتقل دفترك إلى حسابك» (your notebook moved to your account). It can take a minute;
   - «اتحفظ» (saved). A phone has no room for the word: the dot beside the title must be gone. A red `!` means that something was not sent.

   | If you see | Do this |
   |---|---|
   | no bar after two minutes | reload the page, and press the button of the new version if it is there. Still no bar: stop. This device would go on saving in the old notebook |
   | the bar names some edits | they reached GitHub after you closed it. You did not copy yet, so they will be in the copy. Leave the list. After 3.3 look for each one in the account, then press its button |
   | an edit is not sent | stay online until it is. No tool can see an edit that is only on a device |

   From here, if you stop, do [Going back](#going-back), «On the day», or the old notebook takes no edits.

### 3.2 Copy

Open a **new** Terminal window, so nothing is left from the rehearsal.

1. The folders, as in the rehearsal.

   ```sh
   APP=~/daftar-malek
   DATA_REPO=~/YOUR-DATA-REPO
   ```

2. The project and the **real** account.

   ```sh
   export DAFTAR_SB_URL=https://YOUR-PROJECT.supabase.co
   export DAFTAR_SB_KEY=YOUR-PUBLISHABLE-KEY
   export DAFTAR_SB_EMAIL=REAL-ACCOUNT-EMAIL
   ```

3. Its password.

   ```sh
   read -rs DAFTAR_SB_PASSWORD && export DAFTAR_SB_PASSWORD
   ```

4. The newest data. No error.

   ```sh
   git -C "$DATA_REPO" pull
   ```

5. The dry run. It must not say `the old notebook still takes edits`. The number of rows must be the one from the rehearsal, or a little more. **All** of them must be «to add». If not, or if it
   says that the account is not empty: stop, unless step 13 of the rehearsal said the same and you decided then.

   ```sh
   python3 "$APP/scripts/sb_backup.py" import "$DATA_REPO/data"
   ```

6. The copy. This time without `--rehearsal`. The last line must be `PASS: no difference`. (Only if you decided so in step 13 of the rehearsal: add ` --replace` at the end.)

   ```sh
   python3 "$APP/scripts/sb_backup.py" import "$DATA_REPO/data" --apply
   ```

### 3.3 Check, before you open the account

1. Save the account in a folder of its own. The last line is `backed up … rows`, with the number from the dry run.

   ```sh
   python3 "$APP/scripts/sb_backup.py" backup ~/daftar-first-backup
   ```

2. Compare it with GitHub. The last line must be `PASS: no difference`.

   ```sh
   python3 "$APP/scripts/sb_backup.py" compare ~/daftar-first-backup --github "$DATA_REPO/data"
   ```

3. Open `/beta/`, sign in with the real account, and go through [What to look at](#what-to-look-at), beside the old notebook. You can read and search in the old one, but not edit.
4. Add a task and edit a note. Wait for «اتحفظ», reload, and see that they are still there.
5. In the account, add a meeting and look for it in Google Calendar. Then delete the meeting. Now it is the real calendar.

### 3.4 Start using it

1. **The nightly backup must save this account.** In the backups repo, **Settings > Secrets and variables > Actions**, set `DAFTAR_SB_EMAIL` and `DAFTAR_SB_PASSWORD` to the real account. If the job
   was saving another account until now, first move its folder away, or the job stops with `is of another account`:

   ```sh
   cd ~/YOUR-BACKUPS-REPO && git pull && git mv backup backup-before-move && git commit -m "keep the backups from before the move" && git push
   ```

2. **Actions > supabase backup > Run workflow.** It must be green, and the step **Back up the account** must say the number of rows from 3.3 or a little more (the page adds
   some by itself), and a line `files: …`. A green job with a small number is saving the wrong account.
3. Sign in at `/beta/` on every device. Do not use the old address any more.
4. Tell Mohamed that the check passed. Then #234 can be merged: the main address opens the account, and the old notebook moves to `/old/`. Not before.
5. When #234 is published, open the main address on every device, online, and see that it is the account. On the computer where you added PDFs to your books, open one: the files come over by
   themselves. A device can show the old notebook the first time (it opens the page it keeps): reload. A card can come up after signing in:

   | Card | Do this |
   |---|---|
   | «تعديلات لم تُرسل» | press its button, and wait in the old notebook until they are sent. Its bar then names them: make them again in the account |
   | «تعديلات وصلت متأخرة إلى الدفتر القديم» | look for each one in the account first, because those from the day itself were copied. Make again only what is missing, then press its button |

6. If your journal goes to Obsidian: on that computer, open **الملفات** (Files) in the account and link the same folder, before you write in the journal there. Until then no file is written, and
   days written before it get none by themselves.

### 3.5 Compare once more

An old tab, or a device without the new code, can still save in the old notebook, also after #234 is published. This finds those edits. It compares GitHub with `~/daftar-first-backup`, so do
**not** write a new backup in that folder.

1. In the Terminal window of 3.2, or in a new one with its step 1:

   ```sh
   git -C "$DATA_REPO" pull
   ```

2. The last line must be `PASS: no difference`: nothing arrived after the copy.

   ```sh
   python3 "$APP/scripts/sb_backup.py" compare ~/daftar-first-backup --github "$DATA_REPO/data"
   ```

   | If you see | Do this |
   |---|---|
   | `NOTE: it is not what is on GitHub now` at the end | step 1 was not done. Do it, and compare again |
   | `FAIL`, and only `events-…` | nothing. The old page wrote them by itself |
   | `FAIL`, with other names | each one is an edit that is not in the account. On GitHub, **Commits** of the data repo shows them, after «The notebook moved». Make them again in the account |
   | `only in backup` | it was deleted in the old notebook after the copy. Delete it in the account too, if you still want that |

   Never copy again with `--replace` for this: it deletes what you wrote in the account.

## What to look at

Both windows must show the same. We compared all of these in the rehearsal, so a difference is a reason to stop.

| Section | Look at |
|---|---|
| Today, Upcoming, All | the counts, and one task with notes |
| Projects, a course, a book | the steps that are done, the page you reached |
| Clients | the number of clients, one agreement with its payments and its history |
| Content | the count in every column, the longest script to its end, the archive |
| Notes | the number, one with a list, one with a colour and labels |
| Journal | today, and three older days |
| Daily sheet | an old day, and that it is on in Settings |
| Money | the totals of this month and of the last one |
| Focus, Habits, Week, Month | the numbers |
| Countdowns | every picture |
| Files | open a PDF, a picture, and one with an Arabic name |
| Settings | sections and their kinds, routine, team, goals, what you wrote for the assistant, the trash |

These differences are right:

- Settings has a switch for the daily sheet, and no row for the connection to GitHub.
- Clients has a switch for the shared clients.
- In the rehearsal only, Google Calendar and the sleep calendar are not connected.
- After the account was open, `compare` lists up to 40 rows for each opening under `events-…`, «only in account». The page writes there which tasks were put off. A new device writes them again.

## When to stop

Stop, and send Mohamed the last lines of the Terminal. They hold names, ids and counts, never the contents of a row. If the old notebook is closed already (3.1), first do
[Going back](#going-back), «On the day»: until then it takes no edits.

- The last line of a copy or a compare is not `PASS: no difference` (for the compare in 3.5, its own table says what to do).
- One section shows another number or other contents.
- A device still has edits that were not sent, or you cannot reach a device.
- The nightly backup is not green, or saves far fewer rows.
- You are asked for `--replace` in the real account and you do not know why.

What the tool says when something goes wrong. We tried each one. Running the same command again is safe, as long as it has no `--replace`:

| It says | What happened, and what to do |
|---|---|
| `no complete answer` | the network dropped. Run the same command again: it goes on from where it was |
| `sign in: the server answered 400` | a wrong email or password. Type both again |
| `sign in: the server answered 401` | a wrong publishable key |
| `this project has no place for files yet` | `storage.sql` was not run (1.1). No row was written |
| `sign in: the server answered 404` | `DAFTAR_SB_URL` must be only the address of the project, with nothing after `.supabase.co` |
| `reading rows: the server answered 404` | `schema.sql` was not run (1.1) |
| `is refused by the server as too big` | the limit in **Storage > Settings** is under 20 MB. No row was written |
| `the account … is not empty` | it is another account, or someone used it. Nothing was written. `--replace` **deletes** what is in it, after saving it beside the data repo. Right only for an account nobody uses |
| `an edit reached GitHub while this ran` | something still writes there. Do 3.1 again, then `git pull` (3.2, step 4), then the copy with `--replace`. Right only while nobody has used the account |
| `FAIL`, «only in account» | the account was open somewhere. Close it on every device and run the same command again. If it asks for `--replace`: right only while nobody has used this account |

## Going back

**On the day, before you worked in the account.** The old notebook only has to be opened again.

1. Take the file away. The last line must end with `main -> main`.

   ```sh
   cd ~/YOUR-DATA-REPO && git pull && git rm data/moved.json && git commit -m "Open the old notebook again" && git push
   ```

2. Use the old notebook: at the main address, or at `/old/` if #234 is published already. The bar goes away within a minute, everything is there, and it saves again.
3. The copy in the account can stay. The next time, the same command needs `--replace`.

**After some days of work in the account.** What you wrote there is not in the old notebook. It can be put there, because a backup has the same shape as the data repo. We did it once on invented
data: rows, new files and edited files were all there. **Do this together with Mohamed.** Close the account on every device first, and use a new Terminal window with the lines of 3.2, steps 1 to 3.

1. Save the account as it is now.

   ```sh
   python3 "$APP/scripts/sb_backup.py" backup ~/daftar-back
   ```

2. Put its rows in the data repo. The old ones stay in git. If it prints an error, stop: do not go on to steps 3 and 4.

   ```sh
   cd "$DATA_REPO" && git pull && ls ~/daftar-back/manifest.json && rm data/*.json && cp ~/daftar-back/data/*.json data/
   ```

3. Put its files there.

   ```sh
   python3 - <<'END'
   import json, os, shutil
   b = os.path.expanduser("~/daftar-back")
   for path, x in json.load(open(b + "/manifest.json"))["files"].items():
       os.makedirs(os.path.dirname(path), exist_ok=True)
       shutil.copy(b + "/files/" + x["sha256"], path)
   END
   ```

4. Send it.

   ```sh
   git add -A data files && git commit -m "back from the account" && git push
   ```

5. Open the old notebook. It takes edits again by itself: `moved.json` was one of the files that step 2 took away.

## After the move

**The first week.** Each morning open the backups repo. `backup-last-check.txt` must have last night's date. GitHub sends an email when a run fails, not when runs stop.

**After a week, and again before the 30 days end:** do 3.5 once more. It must still say `PASS: no difference`.

**A device you forgot.** Open the main address on it, online, and sign in. If the card «تعديلات لم تُرسل» comes up, it has edits that no tool can see: do what the table in 3.4 says. A device that
went on saving in the old notebook without the new code says nothing. Only 3.5 finds what it saved.

### 30 days after

Do these only when all of this is true:

- [ ] 3.5 says `PASS: no difference`, or everything it named is in the account.
- [ ] Last night's backup is green, and has the rows and the files.
- [ ] One restore was tried from a **nightly** backup into an empty test account (below).
- [ ] Nothing on your computer reads the data repo any more (1.4).
- [ ] `/test/` opens on examples and asks for no key. Since 26 December 2026 the trial copy and the previews of pull requests keep their data in the browser, not in the branch `test` of the data repo.
- [ ] No preview from before that change is left: an old one still saves in that branch when it is opened with the key. Every deploy removes those of closed pull requests. This must print nothing:

  ```sh
  git -C ~/daftar-malek fetch -q origin gh-pages && git -C ~/daftar-malek grep -l 'branch:"test"' FETCH_HEAD -- pr-preview
  ```

  If it names one: close that pull request or push to it, then run Deploy by hand on GitHub (Actions, Deploy, Run workflow, `main`).

**The restore.** Add a test account (1.3). Open a **new** Terminal window and do steps 1 to 3 of the rehearsal, with the email and password of the **test** account. In the real account this would undo
everything since that night. Then get the newest backup, and do the dry run:

```sh
git -C ~/YOUR-BACKUPS-REPO pull
```

```sh
python3 "$APP/scripts/sb_backup.py" restore ~/YOUR-BACKUPS-REPO/backup
```

It must say `account: 0 rows`. If not, stop: it is the wrong account. Then:

```sh
python3 "$APP/scripts/sb_backup.py" restore ~/YOUR-BACKUPS-REPO/backup --apply
```

```sh
python3 "$APP/scripts/sb_backup.py" compare ~/YOUR-BACKUPS-REPO/backup
```

It must end with `PASS: no difference`. Do not open this account to change a meeting: it has the link to your real calendar. Clean it as in the rehearsal, step 12.

When all of the list is true, in this order:

1. Mohamed opens the pull request that removes the key screen and `/old/`.
2. On GitHub, delete the key of the old notebook.
3. Only if the nightly backup runs in another repo: in the data repo, **Settings > Archive this repository**. It can be read, and brought back. Do not delete it: that cannot be undone.
4. Delete the copies on your computer: `~/daftar-first-backup`, and every folder beside the data repo with `.before-` in its name. They hold real data.
