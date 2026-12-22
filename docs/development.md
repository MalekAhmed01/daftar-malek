# Daftar (دفتر) — developer guide

A single-page Arabic (RTL) task/notes app. The whole app ships as ONE static HTML file. There is no framework and no bundler:
the page is kept as plain HTML, CSS and JS files in `src/`, and `scripts/build.py` joins them into one file.

## Layout of this repo

| Path | What it is |
|---|---|
| `src/` | **The app. Work here.** `index.html`, `css/`, `js/`, plus `share/` (the shared-countdown page) and `pwa/` (icons, manifests) |
| `tests/` | Playwright tests (Python). `t_*.py` are the feature tests, `harness.py` the shared browser harness |
| `scripts/` | Build and deploy: `build.py`, `build_pages.sh`, `build_site.sh`, and the `patch_*.py` that make the trial copy and the beta |
| `supabase/beta/` | The beta's database: `schema.sql`, run by hand, and `rls_test.sql` |
| `supabase/space/` | The shared space's database (#115), run by hand, and `rls_test.sql`. Its page is `src/space/`. See "Shared space" below |
| `changes/` | One file per change: a line for developers and the news for users |
| `docs/` | This guide |
| `build/` | Built pages. Git-ignored; made by `scripts/build_pages.sh` |
| `appscript/` | Private Apps Script links on the owner's machine. Git-ignored, never committed |

The published site is not on `main`: the deploy workflow builds it and puts it on the `gh-pages` branch.

**Coming from before 23 Dec 2026** (everything was in `dev/`): move `dev/appscript/` to `appscript/`, install `tests/npmm` again (see Tests), then
delete what is left of `dev/`. On an open branch, merge `main`: git moves your files, and CI says when one stayed in `dev/`. In tests,
`../stage_full.html` is now `../build/stage_full.html`.

In more detail:

- `src/` — **the app's source. Edit these files directly.**
  - `index.html` — the page markup. `@@css/base.css@@`, `@@css/app.css@@` and `@@js@@` mark where the stylesheets and the script go.
  - `css/base.css`, `css/app.css` — the two stylesheets (`app.css` holds the feature styles; later rules win, as in any stylesheet).
    **Colours live only at the top of `base.css`:** «ميرمية» (default) and «رمل» (`data-look="sand"` on `<html>`), each in light and dark. Use the
    variables (`--accent`, `--accent-soft`, `--red`…), never a colour code, and never let a colour be the only sign of something. The look is
    kept in `localStorage` (`daftar-look`), like light/dark (`daftar-theme`). Text sizes are 12, 13, 15, 17, 20 and 26px; larger is for big
    numbers only. The countdown posters keep their own pens. `tests/t_colors.py` checks the colours, their contrast and the sizes.
  - `js/NN_<feature>.js` — the script, one file per feature (two-digit number, lowercase name), joined in name order into one
    `<script>`. A new feature goes in the file it belongs to, or in a new file numbered where it should run; between two used
    numbers, renumber the later files rather than reuse a number. Every file must end with a newline.
  - **The files share one global scope, and the order matters.** Much of the code came from the old patch chain, which added
    features by wrapping an earlier function: `{const _o=openEditor;openEditor=function(...){...;_o(...)}}`. Some wrappers sit in
    a file before the function they wrap (for example `openEditor` lives in `33_tasks_editor.js` and is wrapped in
    `14_layout_routes.js` and `21_theme.js`); that works only because `function` declarations are hoisted. So do not turn such a
    `function` into a `const`, and re-run the whole test list after moving code between files.
  - Some files still hold small pieces of other features where the old patches put them (for example `okScriptUrl` is in
    `27_newversion.js`, `mdInline` in `05_assistant.js`). Search all of `src/js/` before changing a helper.
  - `js/*.owner.js` — only in Malek's own copies (the live notebook with `DAFTAR_OWN=1`, and the trial copy); never in the beta.
  - A line in any `src/` file can start with `@@owner@@` (owner and trial builds only), `@@test@@` (trial build only) or
    `@@notest@@` (every build except trial). The marker is removed from the output. Any other `@@` stops the build with the
    file and line (write `"@"+"@"` in code that really needs it). `tests/t_build.py` checks that owner and trial parts stay
    out of the plain build and the beta.
  - `js/02_meet.js` ends with a `module.exports` line so `tests/meet_t.js` can load it in node; `build.py` drops that line.
- `scripts/build.py` — joins `src/` into one HTML fragment and, for the trial copy, runs `patch_stage.py`; `scripts/build.sh OUT [test]` calls it.
- `scripts/patch_stage.py`, `patch_demo.py`, `patch_beta.py` — turn the built page into the trial copy, the demo and the friends' beta
  (their own storage, data source and names). These still use `rep(old, new)`, which fails the build unless `old` appears exactly once.
- `src/js/31_date_picker.js` — the date and time picker. Write a plain `<input type="date">` or `type="time">` (with `min`/`max` if needed): on a
  computer it gets the notebook's picker and an Arabic value by itself, and still sends `input` and `change`; on a touch screen it stays the
  phone's own. After setting `.value` from code call `pkSync()`; to open it from a button use `if(pkOpen(input))return;` before `showPicker()`.
  Code that must not redraw while someone is in a field asks `focusEl()`, not `document.activeElement`: with the popup open the focus is in it.
  Tried in Chromium and WebKit, not in Firefox. A field where empty means nothing goes in `PK_KEEP`, so it has no «امسح».
- `src/share/countdown.html` + `scripts/build_share.py` — the shared-countdown page, published as `c/` next to every copy (`/c/`, `/test/c/`, `/beta/c/`,
  and in previews). It shows the countdown written after `#` in its address, or all of someone's on one page (`v:2`); nothing is stored or sent. It takes its date code
  from `src/js/29_countdown.js` (between `share:start` and `share:end`) its colours and small cards from `app.css` (between the same two marks), and carries the font
  (`src/share/readex-pro.woff2`, Readex Pro, OFL 1.1, cut down) inside itself. It shares an origin with
  the notebook, so its policy (CSP) allows only its own script and requests to its own site (`connect-src 'self'`): do not loosen it further.
  An open page asks for its own address every 15 minutes, and when you come back to it, and reloads when `share-version` changed.
- Pictures behind countdowns (`src/js/30_countdown_photo.owner.js`, not in the beta) are kept in `files/cdn/<img>.jpg` of the data repo, and on the device in IndexedDB
  (`daftar-cdn`), where the big page on the same device reads them (`img-src blob:`). A shared link carries `mini`, a copy 16 dots wide, not the picture.
- `src/space/` + `scripts/build_space.py` — the shared space (#115): clients, agreements and work that two partners see together. `index.html` +
  `space.css` + `space.js` are its page, `supabase/space/schema.sql` its database (tables, row rules, functions, log) and `rls_test.sql` its
  isolation test. `scripts/try_space.py` runs the whole thing on your computer. See "Shared space" below.

## Build

```sh
sh scripts/build_pages.sh                       # every page the tests open, into build/
sh scripts/build.sh stage.html test             # only the trial build -> build/stage.html
sh scripts/build.sh site.html                   # plain build: no owner-only parts (what the demo and beta start from)
DAFTAR_OWN=1 sh scripts/build.sh own.html       # Malek's own notebook (adds src/js/*.owner.js and the sleep script link)
```

Open `build/stage_full.html` in a browser. When `appscript/sleep_url.txt` exists, the owner and trial builds (`own.html`, `stage.html`, and the
deployed `/` and `/test/` pages) carry that Apps Script link; the script itself still needs its key (`SLEEP_KEY`). Don't post these files.

## Tests

```sh
cd tests
pip install 'playwright>=1.45' && playwright install chromium   # 1.45 or newer: the tests use its clock API
mkdir -p npmm && (cd npmm && npm init -y >/dev/null && npm i mammoth@1.8.0 axe-core@4.10.2 @electric-sql/pglite@0.6.4)   # mammoth stubs a CDN script; axe-core checks accessibility; PGlite is a real Postgres inside node, for the t_space tests
python3 make_fixtures.py        # writes SYNTHETIC data into tests/db_live and four sample files (git-ignored)
python3 t_eventlog.py           # one test (needs build/stage_full.html: run `sh ../scripts/build_pages.sh` first)
sh suite.sh                     # builds every page, then runs the main list
sh suite.sh t_fold t_days       # only these
STRICT=1 sh suite.sh            # a skipped test counts as a failure
PYTHON=/path/to/python T=180 sh suite.sh   # another interpreter, per-test timeout in seconds
JOBS=4 sh suite.sh              # 4 tests at once (about one per CPU core); lines then come in finishing order
```

- `suite.sh` first runs `build_pages.sh` (trial, live, demo and beta pages; all git-ignored names), so tests never run on a stale page. `NO_BUILD=1` skips it.
- `JOBS` is safe because every test has its own browser and in-page fakes, and `suite.sh` refreshes the fixtures once before
  starting. A test must therefore not write a file another test reads, and must wait for a result (`wait_for_function`, a locator)
  rather than sleep a fixed time: under load a fixed sleep is too short.
- A test passes only when it exits 0 and prints `0 failures`. A crash, a timeout or a missing file is reported as a failure with its last output lines, and `suite.sh` exits 1 when anything failed. Skipped tests are listed by name at the end and are not counted as passed.
- `suite.sh` needs `node` (meeting-parser test) and GNU `timeout` (macOS: `brew install coreutils`).
- `testclock.py` starts every test browser at 12:00 Cairo time on today's Cairo date, whatever zone your machine is in. The app changes with the hour (the end-of-day sheet opens by itself from 21:00 to 05:00), so the result must not depend on when or where you run. Fixtures are regenerated when the day changes or `make_fixtures.py` is edited. In a test, take "today" from `testclock.today()`, never from `datetime.date.today()`.
- Fixtures: all data is invented. Some tests address fixed ids (`d1018-3`, `s04`, `pj-site`, ...); `make_fixtures.py` creates them and says which test needs each. Add your own cases there, never real names or real data.
- `t_ios.py` needs WebKit: `playwright install webkit` plus its system libraries (`playwright install-deps webkit`, needs sudo). Without them it prints `SKIP`; with `STRICT=1` that fails the run.
- Screenshots go to git-ignored places (`tests/*.png`, `tests/out/`). `SHOTS_DIR=shots python3 t_content.py` refreshes the tracked reference images on purpose.

- Do not start a run just before midnight Cairo time, and do not run two `suite.sh` at once in the same checkout: the build and the fixtures are shared files.
- Some tests put a fake Apps Script URL into the served page, because the build reads the real ones from private files (`appscript/*.txt`) that are not in the repo.

Tests talk to an in-memory fake GitHub/Supabase (`gh_mock.py`, `sb_mock.py`); nothing real is touched.

## CI, previews and deploy (GitHub Actions)

- **CI** (`.github/workflows/ci.yml`): on every pull request and every push to `main`/`dev`, builds every page and runs the whole
  list with `STRICT=1`, split over 6 parallel jobs of about the same length (`SHARD=k/6`, from the seconds in `tests/times.txt`), each running 4 tests at once (`JOBS=4`) inside Microsoft's
  Playwright image (`mcr.microsoft.com/playwright/python`, same version as the pip package, browsers preinstalled). When every
  changed file is docs (`*.md` outside `changes/`, which is part of the page, `LICENSE`, issue/PR templates, `CODEOWNERS`), the test jobs are skipped. The required check is the
  job named `tests`; it passes when every shard passed or the change is docs only. Bumping Playwright means changing the version in
  both the image tag and the `pip install` line.
- **Preview** (`preview.yml`): every pull request from this repo gets a trial build at
  `https://malekahmed01.github.io/daftar-malek/pr-preview/pr-<N>/` (data from the `test` branch of the data repo, its own browser
  storage). It is removed when the pull request closes. Pull requests from forks get no preview.
- **Deploy** (`deploy.yml`): after CI passes on a push to `main`, builds the site with `sh scripts/build_site.sh site` and publishes it to the
  `gh-pages` branch: `/` (live), `/test/` (trial copy), `/beta/` (friends' beta), `/space/` (the shared space); `/demo/` is kept as it was and `/pr-preview/` is
  left to the preview job. A smoke check (`tests/site_smoke.py`) must pass first.
- **Private inputs** come from repository secrets: `APPSCRIPT_DEMO_URL`, `APPSCRIPT_SLEEP_URL` (written to `appscript/*.txt`, which
  is git-ignored) and `DAFTAR_SB_URL`, `DAFTAR_SB_KEY` (the beta's Supabase project).
- **Version id:** `NV_ID` is a hash of the finished page (`wrap.py`), so rebuilding an unchanged page does not show «نسخة جديدة».
- **News for users:** every pull request that changes the app adds one file to `changes/` (see its README); `build.py` puts its «## news» lines at `@@news@@` in
  `src/js/26_news.js`. After an update every account (own notebook, trial, beta) sees them once. `config/app` remembers the newest release read
  (`seenRelease`) and which ones (`seenNews`), so one that lands after a newer one is still shown.
  In tests the harness marks it as read; `page(news=None)` opens a notebook that has not.
- Build the deployable site locally: `sh scripts/build_site.sh /tmp/site` (add `preview` for one trial build), then
  `python3 tests/site_smoke.py /tmp/site`.
- GitHub Pages serves the `gh-pages` branch (Settings → Pages).

## Data

The app stores user data in a **separate private GitHub repo** through a token the user pastes in Settings. That data is
never in this repo and you will not have it. Use your own sandbox: either the synthetic fixtures above, or create your
own private data repo and token for your own test copy.

Day data (daily sheet, `daysheet`, one document per day), for anything that reads it:

- The sheet's day starts at 06:00 (`evWd()`), the calendar date at midnight (`today()`). Use `dsDoneDay(task)` for the work day a task was finished in.
  Routine ticks have no time, so they stay on the calendar date.
- A document can hold only `{d, sleep}`: a day whose sheet was never opened. No `status`, `mood` or `upd` there.
- `energy` or `mood` 0 means "not recorded" (a sheet that closed by itself), never a low score.
- `sleep` is `{from, to, cuts, min?, auto?}`; `min` is the slept minutes when the script sends them. In the owner and trial builds, `slFill()` in
  `src/js/25_sleepcal.owner.js` fills it from the calendar for the last 60 finished days, 10 a minute, only where it is empty. Days without a
  sleep block are remembered in `localStorage` (`sl-none`) and asked for again after 6 hours (last 3 days) or 14 days. A day the script
  fails on is left for 6 hours. A rejected key or a script that is down is said in Settings under «النوم من الكالندر».

### Saving to GitHub (owner and trial copies)

`src/js/34_github_store.js` keeps every collection as one file, `data/<collection>.json`, in the private data repo.
- An edit shows on screen at once. It is kept in this browser (`gh-pending`) until GitHub has it, and sent in one commit per file.
- A conflict (another device committed first) re-reads the file and puts the waiting edits on top, at most 3 times in a row.
- A failure never empties the notebook. The red pill says why it failed and how many edits are waiting.
- Retries back off from 2 s and stop after 8 tries. A wait GitHub asks for (429, rate limit) covers every call until it is over.
- They start again:
  - on a new edit, when the network comes back, or when the tab is shown again;
  - when the red pill is tapped (for passing failures).
- A dead key, no permission, a missing repo or branch, a refused save (422) or a broken file opens the connect screen instead.
- Two open tabs share the waiting edits. A tab reloads, without putting its edits back, when another tab
  changes the repo or disconnects; a new key saved there is taken in place.
- Changing the repo or disconnecting with edits still waiting asks first.
- Tests: `t_sync_*.py`, against the fake GitHub in `tests/gh_mock.py` (`gh.fail()` forces an answer: a status, headers, or no answer).

## Shared space (`supabase/space/`, #115)

Phase 1A: a database and a standalone page. A merge publishes the page at `/space/`, **but it works only after Malek has run the SQL below
on the live Supabase project by hand**; until then nobody can open a space on it. Previews leave it out (they have no Supabase project).

- **To try it:** `python3 scripts/try_space.py`, then open the address it prints and sign in with the two invented accounts it lists (the second
  one in a private window). It is the real page over the real rules, in memory.

- **To apply:** Supabase > SQL Editor, the beta's project: run `supabase/space/schema.sql` (after `supabase/beta/schema.sql`; safe to run again), then
  `supabase/space/rls_test.sql`. The second one ends with an error on purpose, which rolls it back; the text must start with `ALL PASSED`.
- **Reading** is decided by row level security: the spaces a person is in now. **Writing** goes only through the `space_*` functions;
  no table can be written directly, so nobody can write in another person's name, and the log cannot be changed.
- **Coming in:** a link for one person, or an email address. The email invite waits inside the page for the account that has that (confirmed)
  address; **no message is sent**, and the answer never tells whether the address has an account. This is safe only while
  «Confirm email» is **on** in Supabase > Authentication: it is what proves that an address, at sign-up or after a change, belongs to its account.
- `space_state(space, rev)` answers with everything the page shows, or `null` when nothing changed since `rev`.
- Two people changing one thing: every save carries what the person was looking at (`rev`, the agreement's `version`, or the stage) and
  is refused with 409 when it is no longer so. Errors are an HTTP status plus one word (`not_member`, `not_yours`, `changed`, `gone`, ...).
- Only a video at «اتسلم» (`delivered`) counts, from the agreement's start day (`done_on`, the day in Cairo). Starting a new agreement
  freezes the old one's videos (`deal_id`). Deleting is archiving. A private client is never stored here: it stays in its owner's notebook.
- **The page:** `python3 scripts/build_space.py OUT.html` (`DAFTAR_SB_URL`, `DAFTAR_SB_KEY`, as for the beta) writes one self-contained file.
- **Its address:** `/space/` on the notebook's own site to begin with (decided 22 Dec 2026), so it shares an origin with the notebook, which keeps
  a GitHub token in its storage. A script that ran in the space page could read that token, and a partner writes text into this page. So:
  - its policy (CSP) allows its own script and style by hash and one address to talk to, `esc()` covers all text, and links are checked.
    **Do not loosen any of these**; `t_space_safe` fails if you do. The page uses only its own two storage keys (`daftar-space-*`).
  - **Before an employee or anyone beyond the first partners joins, move it to a separate address.** The page does not know its own address:
    only the output folder in `scripts/build_site.sh` changes, open invite links are made again, and everybody signs in once more. The new host should
    also send `frame-ancestors 'none'`, which a page cannot set itself.
  - The sign-in code is the beta's, taken from `scripts/patch_beta.py` between `share:start` and `share:end`. Accounts are made by hand in Supabase.
  - Invites by email are asked for (`space_invites_mine`) on opening, when the person looks at the page again, and every 30 seconds.
  - Everything is drawn from one `space_state` answer. While the page is on screen it asks every 4 seconds whether anything changed. A
    change is sent first and shown when the new answer arrives, so nothing looks saved that is not. `morph()` changes only what differs,
    so the partner's edits never disturb what you are typing. A half-written form stays when you leave its page, when the partner saves first
    and when the session ends. A new row keeps its id until the save is answered, so sending again never doubles it. Only the session and the last opened space are kept in the browser.
- **Tests:** `t_space` drives two people in two browsers over the real schema, `t_space_fit` checks the layout and accessibility,
  `t_space_slips` what happens when a save goes wrong, `t_space_safe` the warnings and the safety of the page, `t_space_review` what the review of the page found, and `t_space_invite` the invite by
  email. `t_space_db` loads the two real schema files into a real Postgres (PGlite, through `tests/space_db.mjs`) and tries every
  rule as an owner, a partner, an outsider and a visitor. It has one connection, so it does not prove the locking under parallel writes.

### Saving in the friends' beta (Supabase)

`scripts/patch_beta.py` holds the store (`SupabaseDB`), the login and the account window; `supabase/beta/schema.sql` the table, the limits and
the row security.
- **`schema.sql` is run by hand** in Supabase > SQL Editor, again after every change to it (it is safe to repeat). `rls_test.sql` checks the rules.
- Edits wait in this browser (`sbdb:<account>:pending`) until the server has them. The rows are read again first, and nothing is
  written when that read fails.
- A row the server refuses (over 256 KB) is named in the pill, stays in the browser and does not stop the others.
- Every minute, in a visible tab, only ids and stamps are read, then the rows whose stamp changed.
- Logging out ends the session on the server and in the other tabs, and waits for unsent edits of any tab. A tab never takes over
  another account's session: it starts again.
- Days, minutes and timer numbers are cleaned where rows enter the page (`safeDays`, `safeSession`, `safeNums` in `01_core.js`),
  because they are printed as they are.
- Tests: `t_beta*.py` with the fake server `tests/sb_mock.py`; new ones use `tests/beta_harness.py`.

## Shared space (`supabase/space/`, #115)

Phase 1A: a database and a standalone page. A merge publishes the page at `/space/`, **but it works only after Malek has run the SQL below
on the live Supabase project by hand**; until then nobody can open a space on it. Previews leave it out (they have no Supabase project).

- **To try it:** `python3 scripts/try_space.py`, then open the address it prints and sign in with the two invented accounts it lists (the second
  one in a private window). It is the real page over the real rules, in memory.

- **To apply:** Supabase > SQL Editor, the beta's project: run `supabase/space/schema.sql` (after
  `supabase/beta/schema.sql`; safe to run again), then `supabase/space/rls_test.sql`. The second one ends with an error on purpose, which rolls it back; the text must start with `ALL PASSED`.
- **Reading** is decided by row level security: the spaces a person is in now. **Writing** goes only through the `space_*` functions;
  no table can be written directly, so nobody can write in another person's name, and the log cannot be changed.
- **Coming in:** a link for one person, or an email address. The email invite waits inside the page for the account that has that (confirmed)
  address; **no message is sent**, and the answer never tells whether the address has an account. This is safe only while
  «Confirm email» is **on** in Supabase > Authentication: it is what proves that an address, at sign-up or after a change, belongs to its account.
- `space_state(space, rev)` answers with everything the page shows, or `null` when nothing changed since `rev`.
- Two people changing one thing: every save carries what the person was looking at (`rev`, the agreement's `version`, or the stage) and
  is refused with 409 when it is no longer so. Errors are an HTTP status plus one word (`not_member`, `not_yours`, `changed`, `gone`, ...).
- Only a video at «اتسلم» (`delivered`) counts, from the agreement's start day (`done_on`, the day in Cairo). Starting a new agreement
  freezes the old one's videos (`deal_id`). Deleting is archiving. A private client is never stored here: it stays in its owner's notebook.
- **The page:** `python3 scripts/build_space.py OUT.html` (`DAFTAR_SB_URL`, `DAFTAR_SB_KEY`, as for the beta) writes one self-contained file.
- **Its address:** `/space/` on the notebook's own site to begin with (decided 22 Dec 2026), so it shares an origin with the notebook, which keeps
  a GitHub token in its storage. A script that ran in the space page could read that token, and a partner writes text into this page. So:
  - its policy (CSP) allows its own script and style by hash and one address to talk to, `esc()` covers all text, and links are checked.
    **Do not loosen any of these**; `t_space_safe` fails if you do. The page uses only its own two storage keys (`daftar-space-*`).
  - **Before an employee or anyone beyond the first partners joins, move it to a separate address.** The page does not know its own address:
    only the output folder in `scripts/build_site.sh` changes, open invite links are made again, and everybody signs in once more. The new host should
    also send `frame-ancestors 'none'`, which a page cannot set itself.
  - The sign-in code is the beta's, taken from `patch_beta.py` between `share:start` and `share:end` (two parts). Accounts are made by hand in Supabase.
  - Invites by email are asked for (`space_invites_mine`) on opening, when the person looks at the page again, and every 30 seconds.
  - Everything is drawn from one `space_state` answer. While the page is on screen it asks every 4 seconds whether anything changed. A
    change is sent first and shown when the new answer arrives, so nothing looks saved that is not. `morph()` changes only what differs,
    so the partner's edits never disturb what you are typing. A half-written form stays when you leave its page, when the partner saves first
    and when the session ends. A new row keeps its id until the save is answered, so sending again never doubles it. Only the session and the last opened space are kept in the browser.
- **Tests:** `t_space` drives two people in two browsers over the real schema, `t_space_fit` checks the layout and accessibility,
  `t_space_slips` what happens when a save goes wrong, `t_space_safe` the warnings and the safety of the page, and `t_space_invite` the invite by
  email. `t_space_db` loads the two real schema files into a real Postgres (PGlite, through `tests/space_db.mjs`) and tries every
  rule as an owner, a partner, an outsider and a visitor. It has one connection, so it does not prove the locking under parallel writes.

## Workflow (everything through branches + PRs)

1. Start from an issue in the **Ready** column of the [Daftar roadmap](https://github.com/users/mwarith/projects/1) board (or open one with the goal and a "Done when" list).
2. `git switch -c feat/short-name origin/main` (or `fix/…`, `docs/…`, `chore/…`). A `git worktree` keeps `main` clean.
3. Build test-first: a failing test, the smallest fix, then clean up. Run the relevant tests locally.
4. Before the PR: run the `full-review` skill and fix what it finds.
5. Open a PR into `main` with the template. CI runs the whole list; the PR gets a preview link to try it for real.
6. A human merges when `tests` is green. Merging deploys `/`, `/test/`, `/beta/` and `/space/` automatically.

Rules (full list in `CLAUDE.md` and `CONTRIBUTING.md`): never push directly to `main`; never commit tokens, keys, real names or
real user data; never commit a built page; update this guide in the same PR as any
change to a command, path, setting or behaviour.
